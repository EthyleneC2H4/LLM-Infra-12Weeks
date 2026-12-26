"""用小输入检查实验设计。测试目录和学习者的 results/ 完全隔离。"""

import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]


class Experiments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.sandbox = Path(scratch.name)
        shutil.copytree(
            ROOT / "labs", cls.sandbox / "labs", ignore=shutil.ignore_patterns("__pycache__")
        )

    def invoke(self, *args):
        result = subprocess.run(
            [sys.executable, *args],
            cwd=self.sandbox,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            env={**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return result.stdout

    def lab(self, week, *params, tag="base"):
        self.invoke("labs/run.py", str(week), *params, "--tag", tag)
        p = self.sandbox / "results" / f"w{week:02}-{tag}.json"
        return json.loads(p.read_text())["result"]

    def test_batch_comparison_aligns_tokens_instead_of_steps(self):
        self.invoke("labs/budget.py")
        curves = json.loads((self.sandbox / "results/budget.json").read_text())["curves"]
        self.assertEqual([c["batch"] for c in curves], [16, 32])
        for curve, steps in zip(curves, [128, 64], strict=True):
            points = curve["points"]
            self.assertEqual([p["tokens"] for p in points], [0, 5120, 10240, 15360, 20480])
            self.assertEqual(points[-1]["step"], steps)
            self.assertLess(points[-1]["answer_ce"], points[0]["answer_ce"])
        self.assertEqual(curves[0]["points"][0], curves[1]["points"][0])

    def test_short_first_can_make_schedules_coincide(self):
        result = self.lab(11, "--lengths", "1,1,2,2,6,8")
        self.assertEqual(result["static"]["ticks"], 11)
        self.assertEqual(result["static"]["trace"], result["continuous"]["trace"])
        self.assertEqual(result["continuous"]["first_ticks"], [1, 1, 2, 2, 4, 4])

    def test_one_plus_seven_still_weights_the_global_gradient(self):
        if not torch.distributed.is_gloo_available():
            self.skipTest("需要 PyTorch Gloo")
        report = self.lab(7, "--rank0", "1", tag="one")
        self.assertEqual([r["n"] for r in report["ranks"]], [1, 7])
        for rank in report["ranks"]:
            self.assertGreater(rank["naive_max_abs"], 1e-4)
            self.assertLess(rank["weighted_max_abs"], 2e-6)

    def test_quantization_outlier_only_changes_shared_scale_for_the_other_row(self):
        self.invoke("labs/outlier.py")
        data = json.loads((self.sandbox / "results/outlier.json").read_text(encoding="utf-8"))
        small, large = data["cases"]
        self.assertEqual([small["peak"], large["peak"]], [1, 32])
        self.assertEqual(small["per_row"], large["per_row"])
        self.assertNotEqual(small["per_tensor"], large["per_tensor"])
        self.assertEqual(large["per_tensor"], [0.0] * 4)

    def test_device_add_reports_error_and_separate_timings(self):
        data = json.loads(
            self.invoke("labs/device_add.py", "--device", "cpu", "--length", "1003")
        )
        self.assertEqual(data["length"], 1003)
        self.assertEqual(data["max_abs"], 0)
        self.assertGreater(data["whole_us"], 0)
        self.assertIsNone(data["device_us"])

    def test_compiled_path_agrees_with_eager_and_splits_first_call_from_warm(self):
        # backend=eager 验证图捕获与计时路径，不要求笔记本有 C++ 编译器。
        data = json.loads(self.invoke("labs/compile_demo.py", "--backend", "eager"))
        self.assertLess(data["max_abs"], 1e-5)
        for k in ("first_ms", "warm_ms", "eager_ms"):
            self.assertGreater(data[k], 0)

    def test_resume_requires_optimizer_state_and_distinct_data(self):
        base = self.lab(3, "--steps", "20", "--seed", "23")
        reset = self.lab(3, "--steps", "20", "--seed", "23", "--reset-opt", tag="reset")
        self.assertEqual(base["leaked_ids_after"], 0)
        self.assertEqual(base["unique"], sum(base["split"]))
        self.assertLess(base["resume_max_abs"], 1e-6)
        self.assertGreater(reset["resume_max_abs"], 1e-5)
        self.assertEqual(base["validation"], reset["validation"])

    def test_stage_rehearsal_keeps_the_shared_checkpoint(self):
        self.lab(3, "--steps", "10", "--seed", "42")
        folder = self.sandbox / "results"
        protected = {
            p: p.read_bytes()
            for p in (folder / "w03-mid.pt", folder / "w03-base.pt", folder / "w03-base.json")
        }
        trial = self.lab(3, "--steps", "10", "--seed", "73", "--isolated", tag="gate")
        self.assertEqual(trial["seed"], 73)
        self.assertEqual(trial["checkpoint"], "results/runs/w03-gate/w03-base.pt")
        self.assertTrue((self.sandbox / trial["checkpoint"]).is_file())
        for path, data in protected.items():
            self.assertTrue(path.read_bytes() == data, path.name)

    def test_two_processes_agree_with_global_average_after_weighting(self):
        if not torch.distributed.is_gloo_available():
            self.skipTest("需要 PyTorch Gloo")
        out = self.lab(7, "--uneven")
        self.assertEqual([r["n"] for r in out["ranks"]], [2, 6])
        for rank in out["ranks"]:
            self.assertGreater(rank["naive_max_abs"], 1e-4)
            self.assertLess(rank["weighted_max_abs"], 1e-5)

    def test_inference_without_checkpoint_can_bootstrap_and_match_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(self.sandbox / "labs", Path(d) / "labs")
            subprocess.run(
                [sys.executable, "labs/run.py", "9"],
                cwd=d,
                check=True,
                stdout=subprocess.DEVNULL,
                timeout=60,
            )
            out = json.loads((Path(d) / "results/w09-base.json").read_text())["result"]
        self.assertTrue(out["same_tokens"])
        self.assertLess(out["logit_max_abs"], 1e-4)
        self.assertEqual(out["cache_lengths"], [6, 1, 1, 1, 1])
        self.assertEqual(out["kv_bytes_after_each_forward"][-1], 7680)

    def test_round_trip_local_service_recomputes_measures_from_raw_rows(self):
        for tag, flags in [("cached", []), ("plain", ["--no-cache"])]:
            out = self.lab(12, "--requests", "4", "--concurrency", "2", *flags, tag=tag)
            self.assertEqual(len(out["results"]), 4)
            self.assertTrue(all(r["tokens"] == 20 for r in out["results"]))
        self.assertIn("配对 16 个请求，输出不一致 0 个", self.invoke("labs/compare.py"))


class Diagnosis(unittest.TestCase):
    def test_packaged_samples_replay_from_any_directory(self):
        for script, args in [
            ("solutions/w12/diagnose.py", []),
            ("labs/compare.py", ["--example"]),
        ]:
            result = subprocess.run(
                [sys.executable, str(ROOT / script), *args],
                cwd=ROOT / "tests",
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            if args:
                self.assertIn("输出不一致 0 个", result.stdout)
            else:
                report = json.loads(result.stdout)
                self.assertEqual(report["requests"], 64)
                self.assertEqual(report["p95_request"]["request"], 31)
                self.assertEqual(report["qualified"], 63)

    def test_nearest_rank_selects_whole_request_and_both_slo_limits_matter(self):
        script = ROOT / "solutions/w12/diagnose.py"
        if not script.exists():
            self.fail("尚未提供按请求复盘的参考实现")
        summarize = runpy.run_path(str(script))["summarize"]
        # 一个 TTFT 不达标，一个 TPOT 不达标。P95 对应第 19 条而非最大值。
        rows = [
            {
                "request": n,
                "ttft_ms": float(n),
                "tpot_ms": 0.4 if n == 1 else 0.2,
                "queue_ms": float(20 - n),
            }
            for n in range(20, 0, -1)
        ]
        report = summarize(rows, wall_s=2, ttft_limit=19, tpot_limit=0.3)
        self.assertEqual(report["p95_request"]["request"], 19)
        self.assertEqual(report["p95_request"]["queue_ms"], 1)
        self.assertEqual(report["qualified"], 18)
        self.assertEqual(report["goodput_rps"], 9)
        with self.assertRaises(ValueError):
            summarize([], 1, 20, 0.3)


if __name__ == "__main__":
    unittest.main()
