"""render.py: stack.md from stack.json and the facts file. The only writer of stack.md."""
import copy
import json
import os
import re
import subprocess
import sys
import unittest

from tests import helpers

import render

FIX = helpers.ROOT / "tests" / "fixtures" / "render"
RENDER = helpers.SKILL / "scripts" / "render.py"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class RenderTest(unittest.TestCase):
    def setUp(self):
        self._env = dict(os.environ)
        self.dir = helpers.tmpdir()
        os.environ["STACK_SCOUT_DIR"] = str(self.dir)
        self.stack, self.facts = load("stack.json"), load("facts.json")["facts"]

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)

    def test_matches_the_golden_file(self):
        expected = (FIX / "expected.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
        self.assertEqual(render.render(self.stack, self.facts), expected)

    def test_every_number_in_a_project_table_is_a_link(self):
        out = render.render(self.stack, self.facts)
        rows = [l for l in out.splitlines() if l.startswith("| [")]
        self.assertEqual(len(rows), 3)
        for row in rows:
            bare = re.sub(r"\[[^\]]*\]\(https://[^)]*\)", "", row)  # drop every link
            self.assertIsNone(re.search(r"\d", bare), row)

    def test_dropped_candidates_stay_out_of_to_verify(self):
        out = render.render(self.stack, self.facts)
        self.assertNotIn("fastify/fastify", out)
        self.assertNotIn("dropped candidate", out)
        self.assertIn("- brianc/node-postgres licence: no licence GitHub can identify", out)

    def test_partial_stack_starts_with_a_note_and_lists_unchecked(self):
        stack = copy.deepcopy(self.stack)
        stack["partial"], stack["unchecked"] = True, ["github:o/r20", "github:o/r21"]
        out = render.render(stack, self.facts)
        first = out.split("\n## ")[0]
        self.assertIn("Partial result: 2 checks not finished.", first)
        self.assertIn("- github:o/r20: not checked yet", out)

    def test_the_newest_fact_wins(self):
        older = [f for f in self.facts if (f["subject"], f["field"]) == ("github:expressjs/express", "stars")][0]
        newer = dict(older, value=70001, fetched_at="2026-11-27T11:00:00Z")
        for facts in ([newer] + self.facts, self.facts + [newer]):  # whatever the order in the file
            out = render.render(self.stack, facts)
            self.assertIn("[70001](https://github.com/expressjs/express)", out)
            self.assertNotIn("[69687]", out)

    def test_text_cannot_add_headings_or_break_links(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["choice"] = "x\n# Evil | y]("
        stack["layers"][0]["reason"] = "line1\n## H"
        stack["capabilities"][0]["name"] = "- [click](https://evil.example)"
        out = render.render(stack, self.facts)
        self.assertFalse(any(l.startswith("# Evil") for l in out.splitlines()))
        self.assertFalse(any(l.startswith("## H") for l in out.splitlines()))
        self.assertNotIn("[click](https://evil.example)", out)

    def test_odd_urls_stay_one_link(self):
        facts = [dict(f, source="https://e.com/a b)c") if (f["subject"], f["field"]) == ("github:expressjs/express", "stars")
                 else f for f in self.facts]
        out = render.render(self.stack, facts)
        self.assertIn("[69687](https://e.com/a%20b%29c)", out)

    def test_only_https_links(self):
        facts = [dict(f, source="javascript:alert(1)") if (f["subject"], f["field"]) == ("github:expressjs/express", "stars")
                 else f for f in self.facts]
        with self.assertRaises(ValueError):
            render.render(self.stack, facts)

    def test_numbered_start_escapes_the_dot(self):
        self.assertEqual(render.inline("1. first"), "1\. first")
        self.assertEqual(render.inline("2) second"), "2\) second")

    def test_partial_with_nothing_unchecked(self):
        stack = copy.deepcopy(self.stack)
        stack["partial"] = True
        out = render.render(stack, self.facts)
        self.assertIn("Partial result.", out)
        self.assertNotIn("0 checks", out)

    def test_pipes_in_table_cells_are_escaped(self):
        self.assertEqual(render.cell("a|b"), "a\\|b")

    def test_invalid_stack_raises(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "Express has 69687 stars."
        with self.assertRaises(ValueError):
            render.render(stack, self.facts)

    def test_headings_in_order(self):
        out = render.render(self.stack, self.facts)
        heads = [l for l in out.splitlines() if l.startswith("# ") or l.startswith("## ")]
        self.assertEqual(heads, ["# Tech stack", "## Assumed answers", "## Stack by layer", "## Capabilities",
                                 "## Risks", "## Monthly cost", "## To verify", "## Accepted licence conflicts"])

    def test_unknown_estimate_and_accepted_conflict(self):
        stack = copy.deepcopy(self.stack)
        stack["cost"]["monthly_estimate"] = None
        stack["cost"]["unknown_parts"] = ["price:neon"]
        stack["accepted"] = [{"subject": "github:helmetjs/helmet", "what": "Copyleft use reviewed by the owner."}]
        out = render.render(stack, self.facts)
        self.assertIn("Estimate: unknown.", out)
        self.assertIn("- neon: unknown", out)
        self.assertIn("- helmetjs/helmet: Copyleft use reviewed by the owner.", out)


class CliTest(RenderTest):
    def run_cli(self, *args):
        proc = subprocess.run([sys.executable, str(RENDER), *args], capture_output=True, text=True,
                              encoding="utf-8", env=dict(os.environ), timeout=60)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.returncode, json.loads(proc.stdout)

    def test_cli_writes_the_file_with_unix_line_endings(self):
        stack_file = self.dir / "stack.json"
        stack_file.write_text(json.dumps(self.stack), encoding="utf-8")
        code, out = self.run_cli(str(stack_file), "--facts", str(FIX / "facts.json"))
        self.assertEqual(code, 0)
        written = self.dir / "stack.md"
        self.assertEqual(out, {"ok": True, "out": str(written)})
        data = written.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertEqual(data.decode("utf-8"), render.render(self.stack, self.facts))

    def test_cli_explicit_out_and_bad_paths(self):
        stack_file = self.dir / "stack.json"
        stack_file.write_text(json.dumps(self.stack), encoding="utf-8")
        target = self.dir / "report.md"
        self.assertEqual(self.run_cli(str(stack_file), "--facts", str(FIX / "facts.json"), "--out", str(target)),
                         (0, {"ok": True, "out": str(target)}))
        self.assertTrue(target.exists())
        self.assertEqual(self.run_cli(str(stack_file), "--facts", str(FIX / "facts.json"), "--out", str(self.dir))[0], 2)
        self.assertEqual(self.run_cli(str(self.dir / "missing.json"), "--facts", str(FIX / "facts.json"))[0], 2)
        self.assertEqual(self.run_cli(str(stack_file), "--bogus", "x")[0], 2)

    def test_cli_invalid_stack_exits_2(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "since March 2024"
        bad = self.dir / "bad.json"
        bad.write_text(json.dumps(stack), encoding="utf-8")
        code, out = self.run_cli(str(bad), "--facts", str(FIX / "facts.json"), "--out", str(self.dir / "x.md"))
        self.assertEqual((code, out["ok"]), (2, False))
        self.assertTrue(out["errors"])
        self.assertFalse((self.dir / "x.md").exists())


if __name__ == "__main__":
    unittest.main()
