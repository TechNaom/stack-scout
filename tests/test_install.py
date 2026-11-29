"""install.sh and install.ps1: install, rerun, uninstall, and never touch what is not ours."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest

from tests import helpers

ROOT = helpers.ROOT
VERSION = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
RENDER_FIX = ROOT / "tests" / "fixtures" / "render"


def find_bash():
    """Git's bash on Windows (a bare `bash` can be WSL's System32/bash.exe), else bash on PATH."""
    if os.name == "nt":
        for p in [r"C:\Program Files\Git\bin\bash.exe",
                  os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe")]:
            if os.path.exists(p):
                return p
    return shutil.which("bash")


def runners():
    out = []
    bash = find_bash()
    if bash:
        out.append(("bash", lambda *a: [bash, str(ROOT / "install.sh"), *a]))
    if os.name == "nt" and shutil.which("powershell"):
        out.append(("powershell", lambda *a: ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                              "-File", str(ROOT / "install.ps1"), *a]))
    return out


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.cfg = helpers.tmpdir()
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg))
        self.skill = self.cfg / "skills" / "stack-scout"
        self.command = self.cfg / "commands" / "stack-scout.md"
        self.assertTrue(runners(), "no bash or PowerShell to run an installer with")

    def run_installer(self, cmd, *args):
        proc = subprocess.run(cmd(*args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env=self.env, timeout=120)
        return proc.returncode, proc.stdout + proc.stderr

    def snapshot(self):
        return sorted(str(p.relative_to(self.cfg)) for p in self.cfg.rglob("*"))

    def test_install_rerun_and_uninstall(self):
        for name, cmd in runners():
            with self.subTest(installer=name):
                code, out = self.run_installer(cmd)
                self.assertEqual(code, 0, out)
                self.assertIn(f"Installed Stack Scout {VERSION}", out.strip().splitlines()[-1])
                for rel in ["SKILL.md", "questions.json", "scripts/render.py", "scripts/common.py",
                            "data/rules.json", "schema/stack.schema.json", "templates/stack.md", ".stack-scout"]:
                    self.assertTrue((self.skill / rel).is_file(), f"{name}: {rel}")
                self.assertFalse(list(self.skill.rglob("__pycache__")), name)
                self.assertTrue(self.command.is_file(), name)
                marker = (self.skill / ".stack-scout").read_text(encoding="utf-8")
                self.assertIn(f"command-sha256: {sha256(self.command)}", marker)
                self.assertEqual(sorted(p.name for p in self.cfg.iterdir()), ["commands", "skills"])

                # the copied scripts find their own data, schema and template
                py = sys.executable
                check = subprocess.run([py, str(self.skill / "scripts" / "schema.py"), "questions",
                                        str(self.skill / "questions.json")], capture_output=True, text=True)
                self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
                out_md = self.cfg / "out" / "stack.md"
                out_md.parent.mkdir(exist_ok=True)
                state = helpers.tmpdir()
                render = subprocess.run([py, str(self.skill / "scripts" / "render.py"), str(RENDER_FIX / "stack.json"),
                                         "--facts", str(RENDER_FIX / "facts.json"), "--out", str(out_md)],
                                        capture_output=True, text=True, env=dict(os.environ, STACK_SCOUT_DIR=str(state)))
                self.assertEqual(render.returncode, 0, render.stdout + render.stderr)
                expected = (RENDER_FIX / "expected.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
                self.assertEqual(out_md.read_bytes().decode("utf-8"), expected)
                shutil.rmtree(out_md.parent)

                code, out = self.run_installer(cmd)  # a rerun is safe
                self.assertEqual(code, 0, out)
                code, out = self.run_installer(cmd, "--uninstall")
                self.assertEqual(code, 0, out)
                self.assertIn("Removed Stack Scout", out)
                self.assertFalse(self.skill.exists(), name)
                self.assertFalse(self.command.exists(), name)

    def test_foreign_skill_folder_stops_before_any_change(self):
        for name, cmd in runners():
            with self.subTest(installer=name):
                self.skill.mkdir(parents=True, exist_ok=True)
                (self.skill / "SKILL.md").write_text("someone else's", encoding="utf-8")
                before = self.snapshot()
                code, out = self.run_installer(cmd)
                self.assertEqual(code, 1, out)
                self.assertIn("is not ours", out)
                self.assertEqual(self.snapshot(), before)
                shutil.rmtree(self.cfg / "skills")

    def test_foreign_command_stops_before_any_change(self):
        for name, cmd in runners():
            with self.subTest(installer=name):
                self.command.parent.mkdir(parents=True, exist_ok=True)
                self.command.write_text("my own command\n", encoding="utf-8")
                before = self.snapshot()
                code, out = self.run_installer(cmd)
                self.assertEqual(code, 1, out)
                self.assertIn("is not ours", out)
                self.assertEqual(self.snapshot(), before)
                self.command.unlink()

    def test_uninstall_keeps_a_command_edited_by_hand(self):
        for name, cmd in runners():
            with self.subTest(installer=name):
                self.assertEqual(self.run_installer(cmd)[0], 0)
                self.command.write_text(self.command.read_text(encoding="utf-8") + "my note\n", encoding="utf-8")
                code, out = self.run_installer(cmd, "--uninstall")
                self.assertEqual(code, 0, out)
                self.assertTrue(self.command.exists(), name)
                self.assertIn("left in place", out)
                self.assertFalse(self.skill.exists(), name)
                self.command.unlink()


if __name__ == "__main__":
    unittest.main()
