"""Exercise framework checks against isolated repository fixtures."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from check_framework import ROLES


class FrameworkCheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "scripts").mkdir()
        script = Path(__file__).with_name("check_framework.py")
        self.script = self.root / "scripts" / script.name
        shutil.copyfile(script, self.script)
        (self.root / "agents").mkdir()
        (self.root / ".codex/agents").mkdir(parents=True)
        for role in ROLES:
            (self.root / f"agents/{role}.md").touch()
            (self.root / f".codex/agents/{role}.toml").write_text("enabled = true\n")
        (self.root / "README.md").write_text(
            "[Role](agents/reviewer.md#scope)\n[External](https://example.org)\n"
        )
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "README.md"], cwd=self.root, check=True)

    def run_check(self):
        return subprocess.run(
            [sys.executable, self.script], capture_output=True, text=True
        )

    def test_valid_fixture(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reports_all_failures(self):
        (self.root / "agents/reviewer.md").unlink()
        (self.root / ".codex/agents/reviewer.toml").write_text("enabled = [")
        result = self.run_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("agents/reviewer.md: required role file missing", result.stderr)
        self.assertIn(".codex", result.stderr)
        self.assertIn("reviewer.toml:", result.stderr)
        self.assertIn("README.md:1: missing link target", result.stderr)


if __name__ == "__main__":
    unittest.main()
