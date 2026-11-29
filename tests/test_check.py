"""tests/check.py must fail cleanly (FAIL lines, exit 1, no traceback) on bad manifests."""
import json
import os
import shutil
import subprocess
import sys
import unittest

from tests import helpers


def _copy_repo():
    root = helpers.tmpdir()
    shutil.copytree(helpers.ROOT / ".claude-plugin", root / ".claude-plugin")
    shutil.copy2(helpers.ROOT / "LICENSE", root / "LICENSE")
    shutil.copytree(helpers.ROOT / "skills", root / "skills", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(helpers.ROOT / "commands", root / "commands")
    for name in ("install.sh", "install.ps1"):
        shutil.copy2(helpers.ROOT / name, root / name)
    (root / "tests").mkdir()
    shutil.copy2(helpers.ROOT / "tests" / "check.py", root / "tests" / "check.py")
    return root


def _run(root):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    return subprocess.run(
        [sys.executable, str(root / "tests" / "check.py")],
        capture_output=True,
        env=env,
        timeout=60,
    )


def _edit(path, change):
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class CheckScriptTest(unittest.TestCase):
    def assert_fails_cleanly(self, root, message="FAIL:"):
        result = _run(root)
        stdout = result.stdout.decode("utf-8", errors="replace")
        stderr = result.stderr.decode("utf-8", errors="replace")
        self.assertEqual(result.returncode, 1, stdout + stderr)
        self.assertIn("FAIL:", stdout)
        self.assertIn(message, stdout)
        self.assertNotIn("Traceback", stderr)

    def test_good_copy_passes(self):
        result = _run(_copy_repo())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok: 23 checks", result.stdout.decode("utf-8"))

    def test_missing_plugin_json(self):
        root = _copy_repo()
        (root / ".claude-plugin" / "plugin.json").unlink()
        self.assert_fails_cleanly(root, "plugin.json does not parse")

    def test_plugins_is_dict(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "marketplace.json", lambda d: d.update(plugins={"a": 1}))
        self.assert_fails_cleanly(root)

    def test_plugins_is_number(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "marketplace.json", lambda d: d.update(plugins=5))
        self.assert_fails_cleanly(root)

    def test_metadata_is_string(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "marketplace.json", lambda d: d.update(metadata="x"))
        self.assert_fails_cleanly(root)

    def test_version_is_list(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "plugin.json", lambda d: d.update(version=[1]))
        self.assert_fails_cleanly(root)

    def test_version_is_dict(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "plugin.json", lambda d: d.update(version={"v": 1}))
        self.assert_fails_cleanly(root)

    def test_name_with_cjk_character(self):
        root = _copy_repo()
        _edit(root / ".claude-plugin" / "plugin.json", lambda d: d.update(name="stack-\u5b57"))
        self.assert_fails_cleanly(root)


    def test_skill_missing(self):
        root = _copy_repo()
        (root / "skills" / "stack-scout" / "SKILL.md").unlink()
        self.assert_fails_cleanly(root, "SKILL.md is missing")

    def test_hosting_question_with_a_default(self):
        root = _copy_repo()
        def change(bank):
            next(q for q in bank if q["id"] == "hosting")["default"] = "In a cloud"
        _edit(root / "skills" / "stack-scout" / "questions.json", change)
        self.assert_fails_cleanly(root, "never-assumed questions missing or with a default: hosting")

    def test_default_not_an_option(self):
        root = _copy_repo()
        def change(bank):
            next(q for q in bank if q["id"] == "scale")["default"] = "A lot"
        _edit(root / "skills" / "stack-scout" / "questions.json", change)
        self.assert_fails_cleanly(root, "default not one of the options: scale")

    def test_bare_python_in_the_skill(self):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + '\npython "$SS/scripts/run.py" start\n', encoding="utf-8")
        self.assert_fails_cleanly(root, "bare python")

    def test_skill_names_a_missing_script(self):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + '\n$PY "$SS/scripts/nope.py" x\n', encoding="utf-8")
        self.assert_fails_cleanly(root, "scripts that do not exist: nope.py")

    def test_command_without_argument_hint(self):
        root = _copy_repo()
        cmd = root / "commands" / "stack-scout.md"
        cmd.write_text(cmd.read_text(encoding="utf-8").replace("argument-hint:", "hint:"), encoding="utf-8")
        self.assert_fails_cleanly(root, "needs description and argument-hint")

    def _skill_edit(self, old, new):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        self.assertIn(old, text)
        skill.write_text(text.replace(old, new), encoding="utf-8")
        return root

    def test_skill_frontmatter_name(self):
        self.assert_fails_cleanly(self._skill_edit("name: stack-scout", "name: other"), "frontmatter needs name")

    def test_skill_must_use_the_guard_check(self):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        text = skill.read_text(encoding="utf-8").replace('guard.py" check', 'guard.py" verify').replace("guard.py check", "the guard")
        skill.write_text(text, encoding="utf-8")
        self.assert_fails_cleanly(root, "does not use: guard.py check")

    def test_skill_must_use_run_py(self):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace("run.py", "begin.py"), encoding="utf-8")
        self.assert_fails_cleanly(root, "does not use: run.py")

    def test_never_assumed_paragraph_must_name_each_question(self):
        root = _copy_repo()
        skill = root / "skills" / "stack-scout" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace("`budget`", "`money`"), encoding="utf-8")
        self.assert_fails_cleanly(root, "never-assumed rule does not name: budget")

    def test_every_never_assumed_question_keeps_a_null_default(self):
        for qid in ["sourcing", "budget", "hosting_more", "cloud_provider"]:
            with self.subTest(qid=qid):
                root = _copy_repo()

                def change(bank, qid=qid):
                    q = next(q for q in bank if q["id"] == qid)
                    q["default"] = q["options"][0]
                _edit(root / "skills" / "stack-scout" / "questions.json", change)
                self.assert_fails_cleanly(root, f"with a default: {qid}")

    def test_defaultable_questions_keep_a_default(self):
        root = _copy_repo()

        def change(bank):
            next(q for q in bank if q["id"] == "language")["default"] = None
        _edit(root / "skills" / "stack-scout" / "questions.json", change)
        self.assert_fails_cleanly(root, "should keep a default: language")

    def test_skill_must_say_never_assumed(self):
        self.assert_fails_cleanly(self._skill_edit("never assumed", "optional"), "is never assumed")

    def test_bank_breaks_its_schema(self):
        root = _copy_repo()

        def change(bank):
            next(q for q in bank if q["id"] == "scale")["options"] += ["a", "b"]
        _edit(root / "skills" / "stack-scout" / "questions.json", change)
        self.assert_fails_cleanly(root, "more than 4 items")

    def test_bank_unreadable(self):
        root = _copy_repo()
        (root / "skills" / "stack-scout" / "questions.json").write_text("{", encoding="utf-8")
        self.assert_fails_cleanly(root, "questions.json cannot be checked")


    def _installer_edit(self, name, old, new):
        root = _copy_repo()
        path = root / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")
        return root

    def test_installer_missing(self):
        root = _copy_repo()
        (root / "install.ps1").unlink()
        self.assert_fails_cleanly(root, "install.ps1 is missing")

    def test_install_sh_needs_strict_mode(self):
        self.assert_fails_cleanly(self._installer_edit("install.sh", "set -euo pipefail", "set -e"),
                                  "set -euo pipefail")

    def test_install_sh_needs_the_shebang(self):
        self.assert_fails_cleanly(self._installer_edit("install.sh", "#!/usr/bin/env bash", "#!/bin/sh"),
                                  "#!/usr/bin/env bash")

    def test_installers_handle_uninstall(self):
        self.assert_fails_cleanly(self._installer_edit("install.ps1", "--uninstall", "--remove"),
                                  "install.ps1 does not handle --uninstall")

    def test_installers_write_the_marker(self):
        self.assert_fails_cleanly(self._installer_edit("install.sh", ".stack-scout\"", ".mine\""),
                                  "install.sh does not write the marker")


if __name__ == "__main__":
    unittest.main()
