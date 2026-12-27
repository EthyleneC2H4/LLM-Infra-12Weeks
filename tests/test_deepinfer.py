"""The DeepInfer teaching labs run in a bare Python environment, without the upstream engine."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeepInferLessons(unittest.TestCase):
    def run_lab(self, *args, fail=False):
        with tempfile.TemporaryDirectory() as folder:
            job = subprocess.run(
                [sys.executable, "-I", "-S", str(ROOT / "labs/deepinfer_lab.py"), *args],
                cwd=folder,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )
            if fail:
                self.assertNotEqual(job.returncode, 0)
                self.assertNotIn("Traceback", job.stderr)
                return job.stderr
            self.assertEqual(job.returncode, 0, job.stderr)
            return json.loads(job.stdout)

    def test_offline_topology_uses_both_constraints(self):
        default = self.run_lab("08", "--ep", "8", "--cp", "2")
        self.assertEqual((default["dp"], default["world_size"]), (4, 8))
        explicit = self.run_lab("08", "--ep", "2", "--dp", "8")
        self.assertEqual(explicit["world_size"], 8)
        self.assertIn("EP", self.run_lab("08", "--ep", "8", "--cp", "3", fail=True))

    def test_cached_prefix_and_alignment_are_independent(self):
        out = self.run_lab("09", "--cp", "2", "--batch", "31")
        self.assertEqual((out["cached_tokens"], out["aligned_prefill_tokens"]), (28672, 28))
        self.assertEqual(self.run_lab("09", "--uncached", "8192")["cached_tokens"], 24576)
        self.assertIn("uncached", self.run_lab("09", "--uncached", "1", fail=True))

    def test_index_scale_count_and_main_format(self):
        first = self.run_lab("10")
        self.assertEqual(first["index_bytes"], 68)
        self.assertEqual(first["main_bytes"], 288)
        self.assertEqual(self.run_lab("10", "--index-dim", "256")["index_bytes"], 136)
        self.assertIn("32", self.run_lab("10", "--index-dim", "130", fail=True))

    def test_acceptance_excludes_target_and_handles_no_drafts(self):
        first = self.run_lab("11", "--counts", "6:4,0:0,6:3")
        self.assertEqual(
            (first["drafted"], first["accepted"], first["accept_rate"]), (10, 5, 0.5)
        )
        self.assertIsNone(self.run_lab("11", "--counts", "1:1,0:0")["accept_rate"])
        self.assertIn("accept", self.run_lab("11", "--counts", "2:3", fail=True))

    def test_fixed_length_accounting_and_varlen_guard(self):
        out = self.run_lab("12", "--acceptance", "0.4")
        self.assertEqual(out["full_tps_per_device"], 480)
        self.assertEqual(out["estimated_tps_per_device"], 240)
        self.assertEqual(out["estimated_tps_per_user"], 60)
        self.assertIn("0", self.run_lab("12", "--acceptance", "1.1", fail=True))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "benchmark.jsonl"
            path.write_text(
                '{"prefill_window_tokens": 3}\n'
                + json.dumps(
                    {
                        "decode_avg_sps": 8.5,
                        "decode_num_requests": 4,
                        "cp": 2,
                        "nextn": 2,
                        "mtp_varlen": True,
                        "decode_tokens_per_s_per_gpu": 51.0,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertIn("decode_avg_sps", self.run_lab("12", "--jsonl", str(path), fail=True))
            row = self.run_lab("12", "--jsonl", str(path), "--row", "2")
            self.assertEqual(row["full_tps_per_device"], 51.0)
            self.assertIsNone(row["estimated_tps_per_device"])
            self.assertIn(
                "VARLEN",
                self.run_lab(
                    "12", "--jsonl", str(path), "--row", "2", "--acceptance", "0.5", fail=True
                ),
            )

    def test_distributed_samples_match_executable_defaults(self):
        for n in range(8, 13):
            no = f"{n:02}"
            with self.subTest(week=no):
                sample = ROOT / f"examples/deepinfer/w{no}.json"
                self.assertTrue(sample.is_file())
                self.assertEqual(
                    self.run_lab(no), json.loads(sample.read_text(encoding="utf-8"))
                )

    def test_trace_inspects_calls_instead_of_executing_upstream_code(self):
        import runpy

        script = ROOT / "labs/deepinfer_trace.py"
        self.assertTrue(script.is_file())
        locate = runpy.run_path(str(script))["locate"]
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "engine.py"
            f.write_text(
                "raise RuntimeError('must not execute')\nclass Engine:\n    def step(self):\n        # self.schedule()\n        return self.schedule()\n",
                encoding="utf-8",
            )
            self.assertEqual(locate(f, "Engine.step", "self.schedule"), 5)
            with self.assertRaises(ValueError):
                locate(f, "Engine.step", "self.other")

    def test_rearrange_separates_weight_moves_from_dispatch(self):
        frame = self.run_lab("08", "--placement", "5,1,4")
        self.assertEqual(frame["keep"], [1])
        self.assertEqual(frame["local_copy"], [])
        self.assertEqual(frame["from_rank1"], [5, 4])
        variant = self.run_lab("08", "--placement", "2,1,4")
        self.assertEqual(variant["local_copy"], [2])
        self.assertEqual(variant["from_rank1"], [4])
        self.assertIn("placement", self.run_lab("08", "--placement", "1,1,5", fail=True))

    def test_swa_ring_depends_on_model_maximum_not_requested_width(self):
        five = self.run_lab("09", "--nextn", "5")
        self.assertEqual(five["video_min_keep"], 134)
        self.assertEqual(
            (five["video_slots"], five["runtime_slots"], five["min_keep"], five["keep_tokens"]),
            (134, 144, 129, 140),
        )
        one = self.run_lab("09", "--nextn", "1")
        self.assertEqual((one["video_min_keep"], one["min_keep"]), (130, 129))
        self.assertEqual((one["video_slots"], one["runtime_slots"]), (130, 144))
        self.assertEqual(self.run_lab("09", "--nextn", "0")["runtime_slots"], 129)
        self.assertIn("nextn", self.run_lab("09", "--nextn", "6", fail=True))

    def test_last_result_is_returned_only_after_flush(self):
        rows = self.run_lab("11", "--rounds", "2")["events"]
        self.assertEqual([r["collect"] for r in rows], [None, 1, 2])
        self.assertEqual([r["in_flight"] for r in rows], [1, 2, None])
        self.assertEqual(rows[-1]["phase"], "flush")
        self.assertEqual(self.run_lab("11", "--rounds", "1")["events"][-1]["collect"], 1)
        self.assertIn("rounds", self.run_lab("11", "--rounds", "0", fail=True))

    def test_do_not_silently_ignore_options_or_a_negative_prefill_budget(self):
        for args in [
            ("08", "--placement", "5,1,4", "--cp", "2"),
            ("09", "--nextn", "1", "--context", "32"),
            ("11", "--rounds", "1", "--counts", "6:4"),
        ]:
            self.assertIn("独立练习", self.run_lab(*args, fail=True))
        self.assertIn("batch", self.run_lab("09", "--batch", "-1", fail=True))

    def test_window_intersection_and_optional_upstream(self):
        exercise = ROOT / "labs/deepinfer_yoco.py"
        with tempfile.TemporaryDirectory() as temp:
            output = subprocess.check_output(
                [sys.executable, "-I", "-S", str(exercise)], cwd=temp
            )
            data = json.loads(output)
            self.assertEqual(
                data, json.loads((ROOT / "examples/deepinfer/yoco.json").read_text())
            )
            self.assertEqual(
                data["visible"], [[], [], [], [3], [3, 4], [3, 4, 5], [4, 5, 6], [5, 6, 7]]
            )
            self.assertEqual(data["window"], 3)
            self.assertEqual(data["keep"], 5)
            no_checkout = subprocess.run(
                [sys.executable, "-I", "-S", str(exercise), "--official"],
                check=False,
                cwd=temp,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(no_checkout.returncode, 0)
            self.assertIn("upstream/DeepInfer", no_checkout.stderr)
            self.assertNotIn("Traceback", no_checkout.stderr)

    def test_all_twenty_examples_replay_with_the_distributed_files(self):
        import shlex

        replay = ROOT / "examples/deepinfer/walkthrough.json"
        samples = json.loads(replay.read_text(encoding="utf-8"))
        self.assertEqual(len(samples), 20)
        for command, record in samples.items():
            with self.subTest(command=command):
                python, name, *args = shlex.split(command)
                self.assertEqual(python, "python3")
                self.assertIn(name, ["labs/deepinfer_lab.py", "solutions/w12/diagnose.py"])
                if "--jsonl" in args:
                    self.assertEqual(
                        args[args.index("--jsonl") + 1], "examples/deepinfer/teaching.jsonl"
                    )
                result = subprocess.check_output(
                    [sys.executable, "-I", "-S", name, *args],
                    cwd=ROOT,
                    encoding="utf-8",
                    timeout=12,
                )
                self.assertEqual(json.loads(result), record)
