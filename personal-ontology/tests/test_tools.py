"""Run with python -m unittest discover -s tests from the skill directory."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class ToolTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "library"
        self.run_tool("init", self.root)
        self.entry = self.root / "INDEX.yaml"

    def run_tool(self, tool, *args, ok=True):
        result = subprocess.run([sys.executable, SCRIPTS / (tool + ".py"), *args],
                                capture_output=True, text=True,
                                env=dict(os.environ, PERSONAL_ONTOLOGY_HOME=str(self.root)))
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_initialization_is_explicit(self):
        self.assertNotIn("version:", self.entry.read_text())
        self.assertFalse((self.root / ".git").exists())
        self.assertTrue((self.root / ".gitignore").exists())
        self.run_tool("init", ok=False)
        self.entry.write_text("retained")
        self.run_tool("init", self.root, "--git", ok=False)
        self.assertEqual(self.entry.read_text(), "retained")
        other = self.base / "new"
        self.run_tool("init", other, "--git")
        self.assertTrue((other / ".git").is_dir())
        self.run_tool("validate", other)

    def test_selected_root(self):
        self.run_tool("validate")
        self.run_tool("validate", self.base / "absent", ok=False)
        self.assertFalse((self.base / "absent").exists())

    def test_shared_topic_across_root_and_project(self):
        # Check both routes relative to their own indexes.
        folder = self.root / "projects" / "harbor"
        folder.mkdir(parents=True)
        (folder / "access.md").write_text("Read before a visit")
        (folder / "INDEX.yaml").write_text(
            "topics: [{id: access, provides: entry, must_read_when: visiting, file: access.md}]")
        (folder.parent / "INDEX.yaml").write_text(
            "projects: [{id: harbor, match: {aliases: [Port]}, file: harbor/INDEX.yaml}]")
        self.entry.write_text(
            "topics: [{id: arrival, provides: entry, must_read_when: arriving, "
            "file: projects/harbor/access.md}]\n"
            "indexes: [{id: places, provides: locations, file: projects/INDEX.yaml}]")
        self.run_tool("validate")
        (folder / "access.md").unlink()
        self.run_tool("validate", ok=False)

    def test_shared_topic_still_resolves_resource(self):
        resources = self.root / "resources"
        resources.mkdir()
        (resources / "host.md").write_text("host")
        (resources / "INDEX.yaml").write_text(
            "topics: [{id: host, provides: specs, file: host.md}]")
        self.entry.write_text(
            "version: 2\ntopics: [{id: shortcut, provides: workstation, file: resources/host.md}]\n"
            "indexes: [{id: resources, provides: machines, file: resources/INDEX.yaml}]\n"
            "resources: [{ref: host, role: build}]")
        self.run_tool("validate")
        self.entry.write_text(self.entry.read_text().replace("ref: host", "ref: shortcut"))
        self.run_tool("validate", ok=False)

    def test_duplicate_local_topic_or_child_index_fails(self):
        (self.root / "note.md").write_text("A")
        self.entry.write_text("topics:\n  - {id: a, provides: first, file: note.md}\n"
                              "  - {id: b, provides: second, file: ./note.md}")
        self.assertIn("重复", self.run_tool("validate", ok=False).stderr)
        (self.root / "note.md").unlink()
        (self.root / "group").mkdir()
        (self.root / "group/INDEX.yaml").write_text("always: []")
        self.entry.write_text("indexes: [{id: group, provides: first, file: group/INDEX.yaml}]\n"
                              "projects: [{id: app, match: {aliases: [App]}, file: group/INDEX.yaml}]")
        self.assertIn("重复登记索引", self.run_tool("validate", ok=False).stderr)

    def test_skill_is_not_a_shared_topic(self):
        folder = self.root / "demo"
        folder.mkdir()
        (folder / "SKILL.md").write_text("---\nname: demo\ndescription: example\n---\nDo work")
        (folder / "INDEX.yaml").write_text(
            "topics: [{id: sneak, provides: work, file: SKILL.md}]")
        self.entry.write_text(
            "indexes: [{id: area, provides: example, file: demo/INDEX.yaml}]\n"
            "skills: [{id: demo, file: demo/SKILL.md, description: example, use_when: needed}]")
        self.run_tool("validate", ok=False)

    def fingerprint(self, *args):
        output = self.run_tool("fingerprint", *args).stdout
        self.assertRegex(output, r"^[0-9a-f]{64}\n$")
        return output.strip()

    def test_fingerprint_local_edits_without_git(self):
        self.entry.write_text("version: 2\ntopics: [{id: a, provides: x, file: a.md}]")
        topic = self.root / "a.md"
        topic.write_text("北仓 47")
        before = topic.stat()
        original = self.fingerprint()
        self.assertEqual(original, self.fingerprint(self.root))
        self.assertEqual(set(self.root.iterdir()), {self.entry, topic, self.root / ".gitignore"})
        topic.write_text("南仓 83")
        os.utime(topic, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertNotEqual(original, self.fingerprint())
        topic.write_text("北仓 47")
        self.assertEqual(original, self.fingerprint())
        self.entry.write_text("version: 2")
        self.assertNotEqual(original, self.fingerprint())

    def test_fingerprint_private_skill_and_renames(self):
        original = self.fingerprint()
        folder = self.root / "skills" / "demo" / "scripts"
        folder.mkdir(parents=True)
        script = folder / "run.py"
        script.write_bytes(b"pass")
        added = self.fingerprint()
        self.assertNotEqual(original, added)
        script.write_bytes(b"exit()")
        edited = self.fingerprint()
        self.assertNotEqual(added, edited)
        moved = script.rename(folder / "start.py")
        self.assertNotEqual(edited, self.fingerprint())
        moved.unlink()
        self.assertEqual(original, self.fingerprint())

    def test_fingerprint_includes_topics_in_hidden_directories(self):
        for name in (".cache", "__pycache__", ".DS_Store"):
            with self.subTest(directory=name):
                folder = self.root / name
                folder.mkdir()
                self.entry.write_text("version: 2\ntopics:\n"
                                      f"  - {{id: a, provides: x, file: {name}/a.md}}")
                topic = folder / "a.md"
                topic.write_text("old")
                self.run_tool("validate")
                original = self.fingerprint()
                topic.write_text("new")
                self.assertNotEqual(original, self.fingerprint())
                topic.unlink()
                folder.rmdir()

    def test_fingerprint_ignores_finder_and_git_metadata(self):
        original = self.fingerprint()
        (self.root / ".git").mkdir()
        (self.root / ".git" / "HEAD").write_text("noise")
        (self.root / ".DS_Store").touch()
        self.assertEqual(original, self.fingerprint())
        other = self.base / "second library"
        self.run_tool("init", other)
        (other / "INDEX.yaml").write_text("version: 2")
        self.assertNotEqual(original, self.fingerprint(other))

    def test_fingerprint_no_partial_result_or_fallback(self):
        for path in ("", self.base / "absent", self.base):
            self.assertEqual(self.run_tool("fingerprint", path, ok=False).stdout, "")
        outside = self.base / "private.md"
        outside.write_text("secret text")
        link = self.root / "link"
        for target in (outside, self.base):
            link.symlink_to(target)
            self.assertEqual(self.run_tool("fingerprint", ok=False).stdout, "")
            link.unlink()
        os.link(outside, link)
        result = self.run_tool("fingerprint", ok=False)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("secret text", result.stderr)

    def test_bad_data(self):
        for bad in ["version: [1]", "version: 2\nversion: 2", "version: [",
                    "version: 2\nalways: [plain]", "version: 2\ntopic: []",
                    "version: 2\ntopics: [{id: a, provides: foo, file: gone.md}]",
                    "version: 2\nresources: [{ref: nowhere, role: build}]",
                    "version: 2\nalways: [{id: a, content: x}, {id: a, content: y}]",
                    "version: 2\nindexes: [{id: self, file: INDEX.yaml, provides: x}]"]:
            with self.subTest(bad=bad):
                self.entry.write_text(bad)
                self.run_tool("validate", ok=False)

    def test_links_and_unindexed_documents(self):
        outside = self.base / "other.md"
        outside.write_text("private")
        self.entry.write_text("version: 2\ntopics: [{id: a, provides: x, file: ../other.md}]")
        self.run_tool("validate", ok=False)
        (self.root / "link.md").symlink_to(outside)
        self.entry.write_text(self.entry.read_text().replace("../other.md", "link.md"))
        self.run_tool("validate", ok=False)
        (self.root / "link.md").unlink()
        (self.root / "link.md").write_text("topic")
        self.run_tool("validate")
        (self.root / "missed.md").write_text("# missed")
        self.run_tool("validate", ok=False)

    def test_project(self):
        project = self.root / "demo"
        project.mkdir()
        (project / "INDEX.yaml").write_text("version: 2")
        self.entry.write_text("version: 2\nprojects:\n  - id: demo\n    file: demo/INDEX.yaml\n"
                              f"    match: {{local_paths: [{self.base / 'missing'}]}}")
        self.run_tool("validate", ok=False)
        self.run_tool("validate", "--skip-local-paths")

    def test_conflicting_matches(self):
        for name in ("first", "second"):
            (self.root / name).mkdir()
            (self.root / name / "INDEX.yaml").write_text("version: 2")
        self.entry.write_text(
            "version: 2\nprojects:\n"
            "  - {id: first, file: first/INDEX.yaml, match: {aliases: [Demo]}}\n"
            "  - {id: second, file: second/INDEX.yaml, match: {aliases: [demo]}}"
        )
        self.run_tool("validate", ok=False)

    def test_resource_resolution_and_hard_links(self):
        self.entry.write_text(
            "version: 2\nresources: [{ref: host, role: deploy}]\n"
            "indexes: [{id: resources, file: resources/INDEX.yaml, provides: machines}]"
        )
        resources = self.root / "resources"
        resources.mkdir()
        (resources / "INDEX.yaml").write_text(
            "version: 2\ntopics: [{id: host, provides: specs, file: host.md}]"
        )
        host = resources / "host.md"
        host.write_text("# host")
        self.run_tool("validate")
        os.link(host, self.base / "shared.md")
        self.run_tool("validate", ok=False)

    def test_skill(self):
        skill = self.root / "review"
        skill.mkdir()
        self.entry.write_text("version: 2\nskills:\n  - id: review\n    file: review/SKILL.md\n"
                              "    description: inspect\n    use_when: requested")
        self.run_tool("validate", ok=False)
        entry = skill / "SKILL.md"
        entry.write_text("---\nname: other\ndescription: inspect\n---\n# Instructions")
        self.run_tool("validate", ok=False)
        entry.write_text(entry.read_text().replace("other", "review"))
        self.run_tool("validate")


if __name__ == "__main__":
    unittest.main()
