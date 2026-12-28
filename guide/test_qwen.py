"""The project must remain usable from index.html with no local weights or learner records."""

import json
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class QwenGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.page.find(id="localdata").string)

    def test_every_week_goes_from_video_to_source_and_a_local_result(self):
        for section in ("nav", "home", "labs", "resources", "videos"):
            self.assertIsNotNone(self.page.select_one(f'#{section} a[href="#qwen"]'))
        self.assertEqual(len(self.page.select("#qwen [data-q-done]")), 4)
        for n in range(1, 5):
            unit = self.page.select_one(f'[data-q-unit="{n}"]')
            self.assertIsNotNone(unit.select_one("[data-write][data-entry]"))
            self.assertIsNotNone(unit.select_one('a[data-file^="examples/qwen/"][data-line]'))
            self.assertIsNotNone(unit.select_one(".cmd"))
            self.assertIsNotNone(unit.select_one("details"))
            task = unit.select_one("details.q-work")
            self.assertIsNotNone(task)
            self.assertIn(f"python3 labs/qwen_work.py {n}", task.get_text())
            self.assertIsNotNone(
                task.select_one('a[data-file="labs/qwen_practice/answers.py"][data-line]')
            )
            self.assertNotIn("results/qwen/my_tasks.py", self.data["files"])
            links = unit.select(".q-try")
            self.assertEqual(len({a["href"] for a in links}), len(unit.select(".clip")))
            for video in unit.select(".clip"):
                code = video.select_one("a[data-file^='labs/qwen_practice/'][data-line]")
                self.assertIsNotNone(code)
                line = self.data["files"][code["data-file"]].splitlines()[
                    int(code["data-line"]) - 1
                ]
                self.assertIn("def ", line)
                link = video.select_one('a[href^="#qwen-do"]')
                self.assertTrue(unit.find(id=link["href"][1:]))

    def test_video_stops_are_independent_and_land_inside_the_selected_clip(self):
        clips = self.data.get("qwenClips", [])
        self.assertGreaterEqual(len(clips), 8)
        keys = {x["id"] for x in [*self.data["clips"], *self.data["diClips"]]}
        for clip in clips:
            self.assertNotIn(clip["id"], keys)
            keys.add(clip["id"])
            start = int(parse_qs(urlsplit(clip["href"]).query)["t"][0].rstrip("s"))
            self.assertGreater(clip["seconds"], 0)
            self.assertTrue(start <= clip["pause"] < start + clip["seconds"])
            self.assertIsNotNone(self.page.find(attrs={"data-stamp": clip["id"]}))
        # Lesson footers and the review table share each core key.
        self.assertEqual(len({b["data-check"] for b in self.page.select("[data-check]")}), 48)
        self.assertFalse(self.page.select("#qwen [data-check]"))

    def test_demonstration_reports_are_comparable_and_contain_no_test_answers(self):
        cases = []
        for stage in ("base", "lm", "sft", "dpo", "rl"):
            file = f"examples/qwen/{stage}.json"
            self.assertIn(file, list(self.data["files"]))
            data = json.loads(self.data["files"][file])
            self.assertEqual(data["stage"], stage)
            self.assertEqual(data["split"], "dev")
            rows = data["rows"]
            self.assertEqual(data["metrics"]["n"], len(rows))
            self.assertEqual(
                data["metrics"]["route_exact"], sum(r["route"] == r["target"] for r in rows)
            )
            if stage in ("dpo", "rl"):
                self.assertEqual(data["train"]["parent"], "sft")
                self.assertGreater(data["train"]["updates"], 0)
            if stage == "rl":
                self.assertEqual(
                    data["train"]["updates"],
                    sum(len(set(t["scores"])) > 1 for t in data["train"]["trace"]),
                )
            cases.append((data["task"], [(r["text"], r["target"]) for r in rows]))
        self.assertTrue(all(c == cases[0] for c in cases))
        self.assertFalse(
            any(k.startswith(("results/", ".models/")) for k in self.data["files"])
        )

    def test_longer_training_changes_steps_only_and_keeps_the_original_examples(self):
        files = self.data["files"]
        self.assertIn("examples/qwen/longer/sft.json", list(files))
        first = json.loads(files["examples/qwen/sft.json"])
        longer = json.loads(files["examples/qwen/longer/sft.json"])
        self.assertEqual((first["train"]["steps"], longer["train"]["steps"]), (24, 64))
        for key in ("seed", "lr", "batch", "trainable"):
            self.assertEqual(first["train"][key], longer["train"][key])
        self.assertEqual(first["task"], longer["task"])
        self.assertEqual(longer["train"]["trace"][:24], first["train"]["trace"])
        self.assertIsNotNone(self.page.select_one("#q-mode"))

    def test_temperature_comparison_reuses_sft_and_changes_only_the_sampling_setting(self):
        self.assertIsNotNone(self.page.select_one("#q-rollouts"))
        inputs = []
        for group, temp in (("longer", 1), ("explore", 1.6), ("hotter", 3)):
            report = json.loads(self.data["files"][f"examples/qwen/{group}/rl.json"])
            training = report["train"]
            self.assertEqual(training["temperature"], temp)
            self.assertEqual(training["source_run"], "longer")
            inputs.append(
                (
                    training["seed"],
                    training["lr"],
                    training["group"],
                    [(x["text"], x["target"]) for x in training["trace"]],
                )
            )
            self.assertEqual(
                training["updates"], sum(len(set(x["scores"])) > 1 for x in training["trace"])
            )
        self.assertEqual(inputs[0], inputs[1])
        self.assertEqual(inputs[1], inputs[2])
