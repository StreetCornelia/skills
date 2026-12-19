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

    def test_bad_data(self):
        for bad in ["version: 1", "version: 2\nversion: 2", "version: [",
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
