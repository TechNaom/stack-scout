"""validate.py: a stack.json is checked against the schema, the facts, the rules and the prose rules.

Prose may name tools and versions, but never a fact-shaped piece (a count, a percentage, a price, a date or a
licence): those come only from the facts file, rendered by script.
"""
import copy
import json
import os
import subprocess
import sys
import unittest

from tests import helpers

import common
import validate

FIX = helpers.ROOT / "tests" / "fixtures" / "validate"
VALIDATE = helpers.SKILL / "scripts" / "validate.py"

ALLOWED = ["Python 3 with FastAPI", "OAuth 2.0 login", "serves HTTP/2", "files in S3", "runs on EC2",
           "meets ISO 27001", "Postgres 16 for storage", "Apache Kafka for events", "Apache Airflow schedules jobs",
           "commit history is clean"]
REJECTED = ["40k stars", "over 12,000 stars", "350 contributors", "99.9% uptime", "costs $20 a month",
            "Rs 500 per month", "released 2024-03-01", "since March 2024", "in 2023", "MIT licensed",
            "under the Apache License", "uses Apache-2.0", "BUSL-1.1 since"]


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class ProseTest(unittest.TestCase):
    def setUp(self):
        self.licences = validate.load_licences()

    def test_allowed_prose(self):
        for text in ALLOWED:
            with self.subTest(text=text):
                self.assertEqual(validate.prose_errors(text, self.licences), [])

    def test_rejected_prose(self):
        expected = {"40k stars": "40k", "over 12,000 stars": "12,000", "350 contributors": "350 contributors",
                    "99.9% uptime": "9%", "costs $20 a month": "$20", "Rs 500 per month": "Rs 500",
                    "released 2024-03-01": "2024-03-01", "since March 2024": "March 2024", "in 2023": "in 2023",
                    "MIT licensed": "MIT", "under the Apache License": "Apache License", "uses Apache-2.0": "Apache-2.0",
                    "BUSL-1.1 since": "BUSL-1.1"}
        self.assertEqual(sorted(expected), sorted(REJECTED))
        for text in REJECTED:
            with self.subTest(text=text):
                self.assertIn(expected[text], validate.prose_errors(text, self.licences))

    def test_more_fact_shapes(self):
        for text in ["MIT.", "built on MIT-licensed code", "40 ★ on GitHub", "1.2 million users",
                     "40 thousand stars", "since Q3 2024", "GPLv3 only", "under Apache 2.0", "an LGPL library"]:
            with self.subTest(text=text):
                self.assertTrue(validate.prose_errors(text, self.licences))
        for text in ["Python 3.12", "k8s", "5G", "2FA", "web3", "M1 Mac", "2 MB", "16 GB", "submit", "admit"]:
            with self.subTest(text=text):
                self.assertEqual(validate.prose_errors(text, self.licences), [])

    def test_grouped_number_without_a_unit(self):
        self.assertEqual(validate.prose_errors("handles 12,000 requests", self.licences), ["12,000"])

    def test_licence_ids_include_or_later_forms(self):
        ids = self.licences["ids"]
        for gpl in ["GPL-2.0-or-later", "GPL-3.0-or-later", "LGPL-3.0-or-later", "AGPL-3.0-or-later"]:
            self.assertEqual(ids.get(gpl), "copyleft", gpl)
        self.assertTrue(validate.prose_errors("ships as GPL-3.0-or-later", self.licences))


class StackTest(unittest.TestCase):
    def setUp(self):
        self._env = dict(os.environ)
        self.dir = helpers.tmpdir()
        os.environ["STACK_SCOUT_DIR"] = str(self.dir)
        self.stack, self.facts = load("stack.json"), load("facts.json")["facts"]
        self.rules, self.licences = common.load_rules(), validate.load_licences()

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)

    def check(self, stack=None, facts=None):
        return validate.validate(stack or self.stack, self.facts if facts is None else facts, self.rules, self.licences)

    def test_good_stack_passes(self):
        self.assertEqual(self.check(), [])

    def test_schema_error_stops_early(self):
        stack = copy.deepcopy(self.stack)
        del stack["layers"][0]["reason"]
        stack["capabilities"][0]["layer"] = "nowhere"
        errors = self.check(stack)
        self.assertEqual(errors, ["$.layers[0].reason: required"])

    def test_project_missing_from_facts_is_named(self):
        facts = [f for f in self.facts if f["subject"] != "github:fastapi/fastapi"]
        errors = self.check(facts=facts)
        self.assertTrue(any("github:fastapi/fastapi" in e for e in errors), errors)

    def test_required_field_missing_and_to_verify_counts_as_present(self):
        facts = [f for f in self.facts if f["field"] != "latest_release"]
        errors = self.check(facts=facts)
        self.assertTrue(any("latest_release" in e for e in errors), errors)
        facts.append({"subject": "github:fastapi/fastapi", "field": "latest_release", "value": None,
                      "to_verify": "needs a GitHub sign-in: run gh auth login",
                      "source": "https://github.com/fastapi/fastapi", "fetched_at": "2026-11-27T10:00:00Z", "by": "script"})
        self.assertEqual(self.check(facts=facts), [])

    def test_fact_shaped_reason_names_its_path(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "Typed API with 40k stars."
        stack["layers"][0]["risks"] = ["licence moved to BUSL-1.1"]
        errors = self.check(stack)
        self.assertIn('$.layers[0].reason: fact-shaped text "40k"', errors)
        self.assertTrue(any(e.startswith("$.layers[0].risks[0]:") for e in errors), errors)

    def test_capability_outcomes(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["projects"] = []
        stack["capabilities"][0]["outcome"] = "project"
        self.assertTrue(any("$.capabilities[0]" in e for e in self.check(stack)))
        stack["capabilities"][0]["outcome"] = "service"  # backed by a price: fact that is only to_verify
        self.assertEqual(self.check(stack), [])
        stack["capabilities"][0]["outcome"] = "build-yourself"
        stack["layers"][0]["services"] = []
        stack["cost"]["parts"] = []
        self.assertEqual(self.check(stack), [])
        stack["capabilities"][0]["layer"] = "nowhere"
        self.assertTrue(any("$.capabilities[0].layer" in e for e in self.check(stack)))

    def test_service_outcome_needs_services(self):
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["services"] = []
        stack["capabilities"][0]["outcome"] = "service"
        self.assertTrue(any("$.capabilities[0]" in e for e in self.check(stack)))

    def test_private_term_fails_without_repeating_it_and_extracted_warns(self):
        (self.dir / "terms.json").write_text(json.dumps({"private": ["Halvorsen"], "extracted": ["Quillmere"]}),
                                             encoding="utf-8")
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "fits Halvorsen's team"
        errors = self.check(stack)
        self.assertIn("$.layers[0].reason: private term", errors)
        self.assertFalse(any("Halvorsen" in e for e in errors))
        stack["layers"][0]["reason"] = "fits the Quillmere workflow"
        self.assertEqual(self.check(stack), [])
        self.assertEqual(validate.warnings(stack), ["$.layers[0].reason: may name the client (extracted term)"])

    def test_private_name_parts_match_the_guard(self):
        (self.dir / "terms.json").write_text(json.dumps({"private": ["Project Kite"], "extracted": []}), encoding="utf-8")
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "the kite team prefers typed APIs"
        self.assertIn("$.layers[0].reason: private term", self.check(stack))

    def test_extracted_tech_names_do_not_warn(self):
        (self.dir / "terms.json").write_text(json.dumps({"private": [], "extracted": ["FastAPI"]}), encoding="utf-8")
        self.assertEqual(validate.warnings(self.stack), [])

    def test_damaged_terms_file_fails_closed(self):
        for content in ["{bad", "[1, 2]", '{"private": "Halvorsen"}', '{"private": [1, null, ["a"]]}']:
            with self.subTest(content=content):
                (self.dir / "terms.json").write_text(content, encoding="utf-8")
                with self.assertRaises(common.CoreError):
                    self.check()

    def test_bad_facts_shapes_are_errors_not_crashes(self):
        for facts in [[1], [None], "x", [{"subject": "a"}]]:
            with self.subTest(facts=facts), self.assertRaises(common.CoreError):
                self.check(facts=facts)


class CliTest(StackTest):
    def run_cli(self, *args):
        proc = subprocess.run([sys.executable, str(VALIDATE), *args], capture_output=True, text=True,
                              encoding="utf-8", env=dict(os.environ), timeout=60)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.returncode, json.loads(proc.stdout)

    def test_exit_codes(self):
        self.assertEqual(self.run_cli(str(FIX / "stack.json"), "--facts", str(FIX / "facts.json")), (0, {"ok": True}))
        bad = self.dir / "bad.json"
        stack = copy.deepcopy(self.stack)
        stack["layers"][0]["reason"] = "since March 2024"
        bad.write_text(json.dumps(stack), encoding="utf-8")
        code, out = self.run_cli(str(bad), "--facts", str(FIX / "facts.json"))
        self.assertEqual((code, out["ok"]), (2, False))
        self.assertTrue(out["errors"])

    def test_default_facts_file_missing(self):
        code, out = self.run_cli(str(FIX / "stack.json"))
        self.assertEqual((code, out["ok"]), (2, False))
        self.assertTrue(any("facts" in e for e in out["errors"]), out)

    def test_damaged_inputs_exit_2_without_a_traceback(self):
        (self.dir / "terms.json").write_text("{bad", encoding="utf-8")
        code, out = self.run_cli(str(FIX / "stack.json"), "--facts", str(FIX / "facts.json"))
        self.assertEqual((code, out["ok"]), (2, False))
        (self.dir / "terms.json").unlink()
        bad = self.dir / "facts.json"
        bad.write_text('{"facts": [1]}', encoding="utf-8")
        self.assertEqual(self.run_cli(str(FIX / "stack.json"), "--facts", str(bad))[0], 2)

    def test_extracted_term_warns_with_exit_0(self):
        (self.dir / "terms.json").write_text(json.dumps({"private": [], "extracted": ["community"]}), encoding="utf-8")
        code, out = self.run_cli(str(FIX / "stack.json"), "--facts", str(FIX / "facts.json"))
        self.assertEqual((code, out["ok"]), (0, True))
        self.assertTrue(out["warnings"])


if __name__ == "__main__":
    unittest.main()
