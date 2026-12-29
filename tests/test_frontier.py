"""Six paper mechanisms, checked without external libraries or model files."""

import ast
import json
import math
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "labs/frontier.py"


class FrontierExperiments(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "缺少论文配套练习")
        self.lab = runpy.run_path(str(SCRIPT))

    def test_skip_correction_changes_reference_but_not_the_probability(self):
        step = self.lab["rescale"]
        strict = step(5, 0)
        skip = step(5, 8)
        self.assertEqual(strict["old_scale"], 1 / 8)
        self.assertEqual(skip["old_scale"], 1)
        self.assertEqual(step(10, 8)["anchor"], 2)
        self.assertEqual(step(11, 8)["old_scale"], 1 / 512)
        for score in (-10, 2, 5, 10, 11, 1024):
            for threshold in (8, 0):
                row = step(score, threshold)
                self.assertAlmostEqual(row["probability"], 1 / (1 + 6 * math.exp2(-score)))
        self.assertAlmostEqual(skip["probability"], 16 / 19)
        self.assertEqual((strict["weight"], strict["denominator"]), (1, 19 / 16))
        self.assertEqual((skip["weight"], skip["denominator"]), (8, 9.5))

    def test_reorder_without_breaking_an_optimizer_block(self):
        split = self.lab["shard"]
        self.assertEqual(split("ACB", 4)["b_parts"], [2, 10])
        self.assertFalse(split("ACB", 4)["aligned"])
        self.assertTrue(split("ABC", 4)["aligned"])
        self.assertEqual(split("ABC", 4)["b_parts"], [4, 8])
        self.assertEqual(split("ABC", 6)["b_start"], 6)
        self.assertFalse(split("ABC", 6)["aligned"])
        self.assertRaises(ValueError, split, "BBC", 4)
        self.assertRaises(ValueError, split, "ABC", 5)

    def test_pipeline_respects_input_readiness_and_resource_order(self):
        execute = self.lab["overlap"]
        self.assertEqual(execute([2, 2, 2], False)["finish"], 15)
        self.assertEqual(execute([2, 2, 2], True)["starts"], [2, 5, 8])
        self.assertEqual(execute([2, 2, 2], True)["finish"], 11)
        self.assertEqual(execute([2, 2, 9], True)["starts"], [2, 5, 13])
        self.assertEqual(execute([2, 2, 9], True)["finish"], 16)
        delayed = execute([2, 2, 9], True)
        self.assertEqual(delayed["idle_ms"], 5)
        self.assertEqual(delayed["serial_ms"], execute([2, 2, 9], False)["finish"])
        self.assertEqual(execute([2, 2, 2], True)["idle_ms"], 0)
        self.assertEqual(execute([7], True)["finish"], execute([7], False)["finish"])

    def test_tail_batching_defers_work_instead_of_dropping_it(self):
        schedule = self.lab["tail_batches"]
        plain = schedule(False)
        grouped = schedule(True)
        # Number the prompts as in RollPacker Fig. 3. Bar lengths are teaching inputs.
        self.assertEqual(plain["barriers"], [12, 11, 4, 10])
        self.assertEqual(grouped["barriers"], [4, 5, 6, 12])
        self.assertEqual(grouped["accepted"][-1], [3, 5, 12])
        self.assertEqual(grouped["restarted"], [12, 11, 10])
        self.assertEqual(
            (plain["total"], grouped["total"], schedule(True, 12)["total"]), (37, 27, 39)
        )
        for result in [plain, grouped]:
            self.assertEqual(
                sorted(i for step in result["accepted"] for i in step), list(range(1, 13))
            )
            for batch, barrier in zip(result["accepted"], result["barriers"], strict=True):
                self.assertEqual(max(result["durations"][n - 1] for n in batch), barrier)

    def test_reuse_requires_an_identical_live_prefix_and_preserves_document_priority(self):
        edit = self.lab["reuse"]
        raw = edit(False, True)
        ordered = edit(True, True)
        self.assertEqual(raw["uncached"], 2500)
        self.assertEqual(ordered["order"], "ABD")
        self.assertEqual(ordered["priority"], "BAD")
        self.assertEqual((ordered["hit"], ordered["uncached"]), (2000, 520))
        self.assertEqual(ordered["prefix"], "AB")
        cold = edit(True, False)
        self.assertEqual((cold["hit"], cold["uncached"]), (0, 2520))
        self.assertEqual(cold["prefix"], "")

    def test_disaggregated_capacity_is_limited_by_the_slowest_stage(self):
        pool = self.lab["capacity"]
        self.assertEqual([pool(p, 24)["rate"] for p in (4, 5, 6, 7)], [8, 10, 12, 6])
        self.assertEqual(pool(6, 8)["rate"], 8)
        self.assertRaises(ValueError, pool, 0, 12)
        self.assertRaises(ValueError, pool, 8, 12)

    def test_reader_presets_match_cli_executed_outside_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:

            def run(name):
                raw = subprocess.check_output(
                    [sys.executable, "-I", "-S", SCRIPT, name], cwd=tmp, timeout=8
                )
                return json.loads(raw)

            rows = run("all")
            self.assertEqual(
                rows, json.loads((ROOT / "examples/frontier/cases.json").read_text())
            )
            for key in ("fa4", "fsdp", "moe", "roll", "rag", "pd"):
                self.assertEqual(run(key), rows[key])
                self.assertEqual(len(rows[key]), 3)

    def test_each_named_call_recreates_the_recorded_result(self):
        for key, (fn, _) in self.lab["CASES"].items():
            for recorded in self.lab["run"](key):
                with self.subTest(topic=key):
                    expression = ast.parse(recorded.pop("call"), mode="eval").body
                    self.assertEqual(expression.func.id, fn.__name__)
                    self.assertFalse(expression.args)
                    params = {kw.arg: ast.literal_eval(kw.value) for kw in expression.keywords}
                    self.assertEqual(fn(**params), recorded)

    def test_one_case_matches_the_reader_and_does_not_require_a_project_cwd(self):
        rows = json.loads((ROOT / "examples/frontier/cases.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            for name, cases in rows.items():
                for i, case in enumerate(cases, 1):
                    with self.subTest(lesson=name, case=i):
                        got = subprocess.check_output(
                            [sys.executable, "-I", "-S", SCRIPT, name, "--case", str(i)],
                            cwd=tmp,
                            timeout=8,
                        )
                        self.assertEqual(json.loads(got), case)
            for args in [("all", "--case", "1"), ("pd", "--case", "0"), ("rag", "--case", "4")]:
                run = subprocess.run(
                    [sys.executable, "-I", "-S", SCRIPT, *args],
                    check=False,
                    capture_output=True,
                    cwd=tmp,
                    timeout=8,
                )
                self.assertEqual(run.returncode, 2)
                self.assertNotIn(b"Traceback", run.stderr)
