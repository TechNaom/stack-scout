"""Offline repository checks. Run: python tests/check.py"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
MARKET = ROOT / ".claude-plugin" / "marketplace.json"
NAME = "stack-scout"


def _load(path, failures):
    """Parse a JSON object file; record a failure and return {} if it cannot."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        failures.append(f"{path.name} does not parse: {exc}")
        return {}
    if not isinstance(data, dict):
        failures.append(f"{path.name} is not a JSON object")
        return {}
    return data


def _dict(value):
    return value if isinstance(value, dict) else {}


SKILL_DIR = ROOT / "skills" / NAME
NEVER_ASSUMED = ("hosting", "hosting_more", "sourcing", "cloud_provider", "budget")  # the user's call, every run
SCRIPTS_NAMED = ("run.py", "guard.py terms", "guard.py check", "facts.py verify", "validate.py", "render.py")
DEFAULTED = ("private_names", "distribute", "language", "scale")  # these may have a recommended answer


def _text(path, failures):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        failures.append(f"{path.relative_to(ROOT).as_posix()} is missing")
        return ""


def _frontmatter(text):
    """The `key: value` lines between the leading --- fences; {} without them."""
    match = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not match:
        return {}
    return dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)


def _check_skill(failures) -> int:
    """The skill, the command and the question bank (T10). Returns the number of checks run."""
    skill = _text(SKILL_DIR / "SKILL.md", failures)
    meta = _frontmatter(skill)
    if not (meta.get("name", "").strip() == NAME and meta.get("description", "").strip()):
        failures.append("SKILL.md frontmatter needs name: stack-scout and a description")
    plain = skill.replace('"', "")  # $PY "$SS/scripts/guard.py" terms -> .../guard.py terms
    missing = [s for s in SCRIPTS_NAMED if s not in plain]
    if skill and missing:
        failures.append(f"SKILL.md does not use: {', '.join(missing)}")
    command = _frontmatter(_text(ROOT / "commands" / f"{NAME}.md", failures))
    if not (command.get("description", "").strip() and command.get("argument-hint", "").strip()):
        failures.append("commands/stack-scout.md frontmatter needs description and argument-hint")
    bank = None
    try:
        bank = json.loads((SKILL_DIR / "questions.json").read_text(encoding="utf-8"))
        sys.path.insert(0, str(SKILL_DIR / "scripts"))
        import schema  # the skill's own validator
        errors = schema.validate(bank, schema.load("questions"))
        if errors:
            failures.append(f"questions.json: {'; '.join(errors[:3])}")
            bank = None
    except (OSError, ValueError, ImportError) as exc:
        failures.append(f"questions.json cannot be checked: {type(exc).__name__}")
    bank = bank or []
    wrong = [q["id"] for q in bank if q["default"] is not None and q["default"] not in q["options"]]
    if wrong:
        failures.append(f"questions.json: default not one of the options: {', '.join(wrong)}")
    by_id = {q["id"]: q for q in bank}
    assumed = [i for i in NEVER_ASSUMED if i not in by_id or by_id[i]["default"] is not None]
    if assumed:
        failures.append(f"questions.json: never-assumed questions missing or with a default: {', '.join(assumed)}")
    if skill and "never assumed" not in skill:
        failures.append("SKILL.md does not say a null-default question is never assumed")
    rule = " ".join(par for par in re.split(r"\n\s*\n", skill) if "never assumed" in par)
    unnamed = [i for i in NEVER_ASSUMED if skill and f"`{i}`" not in rule]
    if unnamed:
        failures.append(f"SKILL.md never-assumed rule does not name: {', '.join(unnamed)}")
    lost = [i for i in DEFAULTED if i in by_id and by_id[i]["default"] is None]
    if lost:
        failures.append(f"questions.json: question should keep a default: {', '.join(lost)}")
    named = set(re.findall(r'\$PY "\$SS/scripts/([\w.-]+\.py)"', skill))
    absent = sorted(n for n in named if not (SKILL_DIR / "scripts" / n).is_file())
    if absent:
        failures.append(f"SKILL.md names scripts that do not exist: {', '.join(absent)}")
    if re.search(r'\bpython3? "\$SS', skill):
        failures.append('SKILL.md runs a bare python or python3 before "$SS" (use $PY)')
    # T12 live run: each place a fresh agent had to guess is now written down.
    for phrase, why in [("Store stub", "a python3 that only offers to install Python is skipped"),
                        ("an answer, not a default","an answer the problem states is not a default"),
                        ("**Any other failure**", "a facts.py failure other than exit 3 is retried once"),
                        ("facts-<today>.json", "where verify's values are read"),
                        ("A `licence` that is \"to verify\"", "a licence GitHub cannot identify"),
                        ("`accepted` lists", "what goes in accepted")]:
        if skill and phrase not in skill:
            failures.append(f"SKILL.md does not say {why}")
    return 11


def _check_installers(failures) -> int:
    """install.sh and install.ps1 (T11). Returns the number of checks run."""
    sh = _text(ROOT / "install.sh", failures)
    ps = _text(ROOT / "install.ps1", failures)
    if sh and not (sh.startswith("#!/usr/bin/env bash") and "set -euo pipefail" in sh):
        failures.append("install.sh must start with #!/usr/bin/env bash and use set -euo pipefail")
    for name, text in (("install.sh", sh), ("install.ps1", ps)):
        if text and "--uninstall" not in text:
            failures.append(f"{name} does not handle --uninstall")
    for name, text in (("install.sh", sh), ("install.ps1", ps)):
        if text and '.stack-scout"' not in text:
            failures.append(f"{name} does not write the marker .stack-scout")
    try:  # only in a git work tree (a copy for tests is not one)
        out = subprocess.run(["git", "ls-files", "-s", "install.sh"], cwd=ROOT, capture_output=True, text=True,
                             timeout=30)
        if out.returncode == 0 and out.stdout.strip() and not out.stdout.startswith("100755"):
            failures.append("install.sh is not executable in git (git add --chmod=+x install.sh)")
    except (OSError, subprocess.SubprocessError):
        pass
    return 5


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    count = 0

    count += 1
    plugin = _load(PLUGIN, failures)
    count += 1
    market = _load(MARKET, failures)

    plugins = market.get("plugins")
    if isinstance(plugins, list) and plugins:
        first = _dict(plugins[0])
    else:
        first = {}
    metadata = _dict(market.get("metadata"))

    count += 1
    if plugin.get("name") != NAME:
        failures.append(f"plugin.json name is {plugin.get('name')!r}, expected {NAME!r}")

    count += 1
    if first.get("name") != NAME:
        failures.append(f"marketplace.json plugins[0].name is {first.get('name')!r}, expected {NAME!r}")

    count += 1
    versions = (plugin.get("version"), metadata.get("version"), first.get("version"))
    if not (isinstance(versions[0], str) and versions[0] and all(v == versions[0] for v in versions)):
        failures.append(
            "versions must be equal strings: plugin.json %r, marketplace metadata %r, plugins[0] %r"
            % versions
        )

    count += 1
    if plugin.get("license") != "MIT":
        failures.append(f"plugin.json license is {plugin.get('license')!r}, expected 'MIT'")

    count += 1
    if not (ROOT / "LICENSE").is_file():
        failures.append("LICENSE is missing")

    count += _check_skill(failures)
    count += _check_installers(failures)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1
    print(f"ok: {count} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
