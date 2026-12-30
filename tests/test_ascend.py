"""Exercise the job cases offline, without accessing personal model weights or a remote service."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs"))
import ascend as study
import ascend_bench as bench
import ascend_device as device
from ascend_prefix import common_prefix


class AscendCases(unittest.TestCase):
    def test_one_step_injections_stop_at_the_first_difference(self):
        before = torch.get_rng_state()
        result = device.check("cpu", 0, 1, 2)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))
        self.assertTrue(all(err <= 1e-6 for err in result["same"].values()))
        self.assertEqual(result["labels"]["logits"], 0)
        self.assertGreater(result["labels"]["loss"], 0.01)
        self.assertGreater(result["features"]["logits"], 1)

    def test_gradient_shares(self):
        x, w, y = device.data()
        reference = device.step((x, w, y), "cpu", None)["grad"]
        for left in (1, 2, 4, 7):
            a = device.step((x[:left], w, y[:left]), "cpu", None)["grad"]
            b = device.step((x[left:], w, y[left:]), "cpu", None)["grad"]
            weighted = (left * a + (8 - left) * b) / 8
            torch.testing.assert_close(reference, weighted)
            self.assertEqual(torch.allclose(reference, (a + b) / 2), left == 4)

    def test_missing_intervals_and_nearest_rank(self):
        self.assertIsNone(study.per_token(5, 5, 1))
        self.assertIsNone(study.per_token(5, 5, 4))
        self.assertIsNone(study.percentile([], 0.99))
        self.assertEqual(study.per_token(8, 20, 5), 3)
        self.assertEqual(study.percentile(list(range(1, 193)), 0.99), 191)
        a, b, c = study.measure()
        self.assertEqual([a["hits"], b["hits"], c["hits"]], [192, 189, 2])
        self.assertGreater(b["goodput"], a["goodput"])
        self.assertEqual(study.measure(ttft_limit=5)[1]["hits"], 16)
        self.assertAlmostEqual(b["ttft_p99"], 6.3179)

    def test_contiguous_prefix_stops_at_first_change_and_keeps_a_suffix(self):
        self.assertEqual(common_prefix([1, 2, 3, 4], [1, 7, 3, 4], 2), (1, 0))
        self.assertEqual(common_prefix([1, 2, 3, 4], [1, 2, 3, 4], 2), (4, 2))
        self.assertEqual(common_prefix([1, 2], [1, 2, 3], 2), (2, 2))
        with self.assertRaises(ValueError):
            common_prefix([1], [2], 0)

    def test_cost_and_cache_boundaries(self):
        full, fast, slow = study.reuse()
        self.assertEqual(fast["reused_tokens"], 368)
        self.assertEqual(fast["payload_mib"], 8.625)
        self.assertGreater(fast["saved_ms"], 0)
        self.assertLess(slow["saved_ms"], 0)
        self.assertEqual(full["transfer_ms"], 0)
        self.assertEqual(study.reuse(bandwidth=32)[1]["reuse_path_ms"], 387.372)
        for speed in [math.inf, math.nan, 0, -2]:
            with self.assertRaises(ValueError):
                study.reuse(bandwidth=speed)
        trace = study.read("ascend/qwen-prefix.json")
        trace["same_top1"] = False
        with self.assertRaises(ValueError):
            study.reuse(trace=trace)
        trace.update(same_top1=True, full_median_ms=1)
        self.assertIsNone(study.reuse(trace=trace)[1]["break_even_mib_s"])

    def test_ttft_can_hide_a_pd_stall(self):
        cases = study.split()
        self.assertEqual([r["last_ttft"] for r in cases], [32, 32, 32])
        self.assertEqual([r["last_gap"] for r in cases], [3, 10, 42])
        self.assertEqual(cases[-1]["last_tpot"], 12)
        for row in cases:
            for event in row["events"]:
                self.assertLessEqual(event["first_ms"], event["kv_ready_ms"])
                self.assertGreater(event["second_ms"], event["kv_ready_ms"])
                self.assertLess(event["second_ms"], event["last_ms"])

    def test_sentinel_exposes_an_invisible_tail_overwrite(self):
        for length in (1, 16, 64, 127, 128, 129, 1003, 1008, 1009):
            unsafe, safe, small = study.tile(length=length)
            self.assertTrue(unsafe["valid_output_ok"])
            self.assertEqual(unsafe["overwrites"], (-length) % 16)
            self.assertEqual(safe["overwrites"], 0)
            self.assertEqual(small["overwrites"], 0)
            self.assertEqual(
                safe["double_buffer_bytes"], 2 * small["double_buffer_bytes"]
            )

    def test_evidence_for_overlap_and_rollout(self):
        self.assertEqual([r["finish_ms"] for r in study.train()], [14, 8, 12])
        examples = study.rollout()
        self.assertEqual([r["effective"] for r in examples], [1, 1, 4])
        self.assertEqual([r["route_correct"] for r in examples], [13, 13, 12])

    def test_service_summary_only_keeps_the_teaching_fields(self):
        sample = study.read("ascend/evalscope.json")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            for row in sample["groups"]:
                raw = {**row, "private_test_value": "discard me"}
                path = base / "benchmark_summary.json"
                path.write_text(json.dumps(raw), encoding="utf-8")
                trace = row["server_trace"]
                self.assertEqual(bench.summary(base, trace, 6), row)
                with self.assertRaises(ValueError):
                    bench.summary(base, trace[:-1], 6)
