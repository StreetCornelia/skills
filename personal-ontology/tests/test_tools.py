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
        self.shared = self.root / "global"
        self.shared.mkdir()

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

    def harbor(self):
        folder = self.root / "projects" / "harbor"
        folder.mkdir(parents=True)
        (folder / "access.md").write_text("Read before a visit")
        (folder / "INDEX.yaml").write_text(
            "topics: [{id: access, provides: entry, must_read_when: visiting, file: access.md}]")
        (folder.parent / "INDEX.yaml").write_text(
            "projects: [{id: harbor, match: {aliases: [Port]}, file: harbor/INDEX.yaml}]")
        self.entry.write_text(
            "indexes:\n  - {id: places, provides: locations, discover: true, file: projects/INDEX.yaml}\n")
        return folder

    def test_alias_only_project_and_shared_global_topic(self):
        folder = self.harbor()
        self.run_tool("validate")
        (self.shared / "author.md").write_text("Check the signature.")
        self.entry.write_text(self.entry.read_text() +
                              "topics: [{id: author, provides: author, must_read_when: export, "
                              "file: global/author.md}]")
        index = folder / "INDEX.yaml"
        index.write_text("topics:\n  - {id: access, provides: entry, file: access.md}\n"
                         "  - {id: byline, provides: author, ref: author, must_read_when: visiting}")
        self.run_tool("validate")
        index.write_text(index.read_text().replace("ref: author", "ref: missing"))
        self.assertIn("ref", self.run_tool("validate", ok=False).stderr)
        index.write_text(index.read_text().replace("ref: missing", "ref: author, file: access.md"))
        self.assertIn("file 或 ref", self.run_tool("validate", ok=False).stderr)

    def test_only_projects_can_refer_to_root_topics(self):
        (self.shared / "label.md").write_text("General label")
        self.entry.write_text("topics: [{id: label, provides: x, file: global/label.md}]\n"
                              "indexes: [{id: more, provides: y, file: global/INDEX.yaml}]")
        (self.shared / "INDEX.yaml").write_text("topics: [{id: alias, provides: example, ref: label}]")
        self.assertIn("只有项目", self.run_tool("validate", ok=False).stderr)

    def test_project_index_must_be_physically_unique(self):
        folder = self.harbor()
        registry = folder.parent / "INDEX.yaml"
        registry.write_text("projects:\n"
                            "  - {id: harbor, match: {aliases: [Port]}, file: harbor/INDEX.yaml}\n"
                            "  - {id: Harbor, match: {aliases: [Bay]}, file: Harbor/INDEX.yaml}")
        self.run_tool("validate", ok=False)  # Same file on macOS, missing on case-sensitive volumes.

    def test_remote_identity_includes_host_and_repository(self):
        registry = self.harbor().parent / "INDEX.yaml"
        (registry.parent / "bay").mkdir()
        (registry.parent / "bay/INDEX.yaml").write_text("always: []")
        registry.write_text(
            "projects:\n"
            "  - {id: harbor, match: {git_remotes: ['https://git.example.org/team/board.git']}, file: harbor/INDEX.yaml}\n"
            "  - {id: bay, match: {git_remotes: ['git@other.example.org:team/board.git']}, file: bay/INDEX.yaml}")
        self.run_tool("validate")
        registry.write_text(registry.read_text().replace("other.example.org", "git.example.org"))
        self.assertIn("冲突", self.run_tool("validate", ok=False).stderr)

    def test_unregistered_hidden_project(self):
        hidden = self.root / "projects" / ".cache"
        hidden.mkdir(parents=True)
        (hidden / "INDEX.yaml").write_text("always: []")
        self.assertIn("未被索引引用", self.run_tool("validate", ok=False).stderr)

    def test_global_cannot_read_project_content(self):
        folder = self.harbor()
        root = self.entry.read_text()
        (folder / "notes").mkdir()
        (folder / "notes/INDEX.yaml").write_text("always: []")
        for extra in [
            "topics: [{id: shortcut, provides: entry, file: projects/harbor/access.md}]",
            "  - {id: bypass, provides: entry, discover: true, file: projects/harbor/notes/INDEX.yaml}",
            "projects: [{id: notes, match: {aliases: [Notes]}, file: projects/harbor/notes/INDEX.yaml}]",
        ]:
            with self.subTest(extra=extra):
                self.entry.write_text(root + extra)
                self.assertIn("全局", self.run_tool("validate", "--skip-local-paths", ok=False).stderr)
        (folder / "notes/INDEX.yaml").unlink()
        self.entry.write_text(root + "topics: [{id: link, provides: x, file: projects/harbor/access.md}]")
        self.assertIn("旧库", self.run_tool("validate", "--legacy").stdout)
        (folder / "access.md").unlink()
        self.run_tool("validate", "--legacy", ok=False)

    def test_no_extra_scope_or_undiscovered_registry(self):
        (self.root / "regional").mkdir()
        (self.root / "regional/INDEX.yaml").write_text("always: []")
        self.entry.write_text("version: 2\nindexes: [{id: region, provides: x, file: regional/INDEX.yaml}]")
        self.assertIn("全局", self.run_tool("validate", ok=False).stderr)
        self.run_tool("validate", "--legacy")
        (self.root / "regional/INDEX.yaml").unlink()
        folder = self.harbor()
        root = self.entry.read_text()
        self.entry.write_text(root.replace("discover: true", "discover: false"))
        self.assertIn("discover", self.run_tool("validate", ok=False).stderr)
        self.entry.write_text(root)
        registry = folder.parent / "INDEX.yaml"
        original = registry.read_text()
        for candidate in [original.replace("id: harbor", "id: other"), original + "\nalways: [{id: all, content: x}]",
                          original + "\ntopics: [{id: sneak, file: harbor/access.md, provides: x}]"]:
            registry.write_text(candidate)
            self.run_tool("validate", ok=False)
        registry.write_text(original)
        index = folder / "INDEX.yaml"
        index.write_text(index.read_text() + "\nprojects: [{id: hidden, file: hidden/INDEX.yaml, match: {aliases: [Hidden]}}]")
        (folder / "hidden").mkdir()
        (folder / "hidden/INDEX.yaml").write_text("always: []")
        self.assertIn("项目清单", self.run_tool("validate", ok=False).stderr)

    def test_project_skill_and_resource(self):
        folder = self.harbor()
        (self.shared / "resources").mkdir()
        (self.shared / "resources/INDEX.yaml").write_text("topics: [{id: boat, provides: ship, file: boat.md}]")
        (self.shared / "resources/boat.md").write_text("Shared vessel")
        self.entry.write_text(self.entry.read_text() +
                              "  - {id: equipment, provides: ships, file: global/resources/INDEX.yaml}\n")
        skill = folder / "skills" / "board"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: board\ndescription: boarding\n---\nRead ticket")
        (skill.parent / "INDEX.yaml").write_text(
            "skills: [{id: board, file: board/SKILL.md, description: boarding, use_when: arriving}]")
        index = folder / "INDEX.yaml"
        index.write_text(index.read_text() + "\nresources: [{ref: boat, role: transport}]\n"
                         "indexes: [{id: methods, provides: work, discover: true, file: skills/INDEX.yaml}]")
        self.run_tool("validate")
        original = index.read_text()
        index.write_text(original.replace("discover: true", "discover: false"))
        self.assertIn("discover", self.run_tool("validate", ok=False).stderr)
        index.write_text(original)
        catalog = skill.parent / "INDEX.yaml"
        methods = catalog.read_text()
        catalog.write_text(methods + "\nalways: [{id: leak, content: rule}]")
        self.assertIn("always", self.run_tool("validate", ok=False).stderr)
        catalog.write_text(methods)
        self.entry.write_text(self.entry.read_text() +
                              "skills: [{id: board, file: projects/harbor/skills/board/SKILL.md, "
                              "description: boarding, use_when: arriving}]")
        self.assertIn("全局", self.run_tool("validate", ok=False).stderr)

    def test_shared_topic_still_resolves_resource(self):
        resources = self.shared / "resources"
        resources.mkdir()
        (resources / "host.md").write_text("host")
        (resources / "INDEX.yaml").write_text(
            "topics: [{id: host, provides: specs, file: host.md}]")
        self.entry.write_text(
            "version: 2\ntopics: [{id: shortcut, provides: workstation, file: global/resources/host.md}]\n"
            "indexes: [{id: resources, provides: machines, file: global/resources/INDEX.yaml}]\n"
            "resources: [{ref: host, role: build}]")
        self.run_tool("validate")
        self.entry.write_text(self.entry.read_text().replace("ref: host", "ref: shortcut"))
        self.run_tool("validate", ok=False)

    def test_duplicate_local_topic_or_child_index_fails(self):
        (self.shared / "note.md").write_text("A")
        self.entry.write_text("topics:\n  - {id: a, provides: first, file: global/note.md}\n"
                              "  - {id: b, provides: second, file: ./global/note.md}")
        self.assertIn("重复", self.run_tool("validate", ok=False).stderr)
        (self.shared / "note.md").unlink()
        (self.shared / "group").mkdir()
        (self.shared / "group/INDEX.yaml").write_text("always: []")
        self.entry.write_text("indexes: [{id: group, provides: first, file: global/group/INDEX.yaml}, "
                              "{id: app, provides: second, file: global/group/INDEX.yaml}]")
        self.assertIn("重复登记索引", self.run_tool("validate", ok=False).stderr)

    def test_skill_is_not_a_shared_topic(self):
        folder = self.shared / "skills" / "demo"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("---\nname: demo\ndescription: example\n---\nDo work")
        (folder.parent / "INDEX.yaml").write_text(
            "skills: [{id: demo, file: demo/SKILL.md, description: example, use_when: needed}]")
        self.entry.write_text(
            "indexes: [{id: methods, provides: example, discover: true, file: global/skills/INDEX.yaml}]\n")
        self.run_tool("validate")
        root = self.entry.read_text()
        for name in ("SKILL.md", "skill.md"):
            with self.subTest(name=name):
                self.entry.write_text(root +
                                      "topics: [{id: sneak, provides: work, file: global/skills/demo/" + name + "}]")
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
        self.assertEqual(set(self.root.iterdir()), {self.entry, topic, self.root / ".gitignore", self.shared})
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
                folder = self.shared / name
                folder.mkdir()
                self.entry.write_text("version: 2\ntopics:\n"
                                      f"  - {{id: a, provides: x, file: global/{name}/a.md}}")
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
        (self.shared / "link.md").symlink_to(outside)
        self.entry.write_text(self.entry.read_text().replace("../other.md", "global/link.md"))
        self.run_tool("validate", ok=False)
        (self.shared / "link.md").unlink()
        (self.shared / "link.md").write_text("topic")
        self.run_tool("validate")
        (self.root / "missed.md").write_text("# missed")
        self.run_tool("validate", ok=False)

    def test_project(self):
        registry = self.harbor().parent / "INDEX.yaml"
        registry.write_text(registry.read_text().replace("aliases: [Port]", f"local_paths: [{self.base / 'missing'}]"))
        self.run_tool("validate", ok=False)
        self.run_tool("validate", "--skip-local-paths")

    def test_conflicting_matches(self):
        registry = self.harbor().parent / "INDEX.yaml"
        for name in ("first", "second"):
            (registry.parent / name).mkdir()
            (registry.parent / name / "INDEX.yaml").write_text("version: 2")
        registry.write_text(
            "version: 2\nprojects:\n"
            "  - {id: harbor, file: harbor/INDEX.yaml, match: {aliases: [Port]}}\n"
            "  - {id: first, file: first/INDEX.yaml, match: {aliases: [Demo]}}\n"
            "  - {id: second, file: second/INDEX.yaml, match: {aliases: [demo]}}"
        )
        self.assertIn("冲突", self.run_tool("validate", ok=False).stderr)

    def test_resource_resolution_and_hard_links(self):
        self.entry.write_text(
            "version: 2\nresources: [{ref: host, role: deploy}]\n"
            "indexes: [{id: resources, file: global/resources/INDEX.yaml, provides: machines}]"
        )
        resources = self.shared / "resources"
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
        skill = self.shared / "skills" / "review"
        skill.mkdir(parents=True)
        self.entry.write_text("indexes: [{id: methods, provides: tasks, file: global/skills/INDEX.yaml, discover: true}]")
        (skill.parent / "INDEX.yaml").write_text("version: 2\nskills:\n  - id: review\n    file: review/SKILL.md\n"
                              "    description: inspect\n    use_when: requested")
        self.run_tool("validate", ok=False)
        entry = skill / "SKILL.md"
        entry.write_text("---\nname: other\ndescription: inspect\n---\n# Instructions")
        self.run_tool("validate", ok=False)
        entry.write_text(entry.read_text().replace("other", "review"))
        self.run_tool("validate")


if __name__ == "__main__":
    unittest.main()
