"""Live smoke test against the real GitHub API. Not part of the fast tests (no `test_` prefix).

  python tests/smoke_live.py

Needs a GitHub sign-in (GITHUB_TOKEN, or `gh auth login`); without one it prints `skip: no GitHub token` and exits 0.
Runs in a temporary state folder: verifies three real repositories, checks the facts, writes a small stack.json,
validates and renders it, and prints `ok` with the GraphQL points used. The token is never printed.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "stack-scout" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import common  # noqa: E402

REPOS = ["expressjs/express", "fastapi/fastapi", "atom/atom"]


def run(script, *args, env):
    proc = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=300)
    try:
        out = json.loads(proc.stdout)
    except ValueError:
        sys.exit(f"FAIL: {script} printed no JSON (exit {proc.returncode}): {proc.stderr[-300:]}")
    return proc.returncode, out


def main() -> int:
    common.utf8_stdout()
    if not common.get_token():
        print("skip: no GitHub token")
        return 0
    work = pathlib.Path(tempfile.mkdtemp(prefix="stack-scout-smoke-"))
    env = dict(os.environ, STACK_SCOUT_DIR=str(work / "state"))
    env.pop("STACK_SCOUT_GITHUB_API", None)  # the real API, whatever a test left behind
    os.environ["STACK_SCOUT_DIR"] = env["STACK_SCOUT_DIR"]
    code, out = run("facts.py", "verify", *REPOS, env=env)
    if code != 0 or out.get("mode") != "graphql":
        sys.exit(f"FAIL: facts.py verify exit {code}: {out}")
    facts = {(f["subject"], f["field"]): f for f in common.load_facts(common.facts_path())}
    for repo in ["expressjs/express", "fastapi/fastapi"]:
        for field in common.load_rules()["required_fields"]:
            if (f"github:{repo}", field) not in facts:
                sys.exit(f"FAIL: {repo} has no {field} fact")
    if facts[("github:atom/atom", "archived")]["value"] is not True:
        sys.exit("FAIL: atom/atom is expected to be archived; pick another archived repository")
    stack = {
        "schema": 1, "facts_as_of": common.today_utc(), "partial": False, "unchecked": [], "assumed": [],
        "layers": [{"layer": "api", "choice": "Express", "reason": "Small HTTP layer for a web service.",
                    "alternative": {"name": "Fastify", "why_not": "Fewer middleware packages the team knows."},
                    "projects": [{"subject": "github:expressjs/express"}], "services": [], "risks": []}],
        "capabilities": [{"id": "c1", "name": "Public HTTP API", "layer": "api", "outcome": "project"}],
        "accepted": [], "cost": {"monthly_estimate": None, "currency": "USD", "parts": [], "unknown_parts": []},
    }
    stack_file = work / "stack.json"
    stack_file.write_text(json.dumps(stack), encoding="utf-8")
    code, out = run("validate.py", str(stack_file), env=env)
    if code != 0:
        sys.exit(f"FAIL: validate.py: {out}")
    code, out = run("render.py", str(stack_file), env=env)
    if code != 0 or not (work / "stack.md").is_file():
        sys.exit(f"FAIL: render.py: {out}")
    points = json.loads((work / "state" / "run.json").read_text(encoding="utf-8"))["github_points"]
    print(f"ok (GraphQL points used: {points}; stars of express: {facts[('github:expressjs/express', 'stars')]['value']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
