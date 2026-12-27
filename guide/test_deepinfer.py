"""Reader integration for the five optional DeepInfer modules."""

import json
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class DeepInferGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.find(id="localdata").string)

    def test_topic_is_discoverable_without_changing_core_lessons(self):
        for start in ("nav", "home", "videos", "resources", "labs"):
            with self.subTest(start=start):
                self.assertIsNotNone(self.book.select_one(f'#{start} a[href="#deepinfer"]'))
        self.assertEqual(len(self.book.select(".lesson-end [data-check]")), 48)
        self.assertEqual(len(self.data["clips"]), 36)
        self.assertEqual(len(self.book.select("#deepinfer [data-di-check]")), 5)

    def test_each_week_has_a_focused_video_source_lab_and_recall(self):
        for i in range(8, 13):
            no = f"{i:02}"
            with self.subTest(week=no):
                self.assertIsNotNone(self.book.select_one(f'#w{no} a[href="#deepinfer-{no}"]'))
                unit = self.book.select_one(f'#deepinfer [data-di-unit="{no}"]')
                self.assertIsNotNone(unit)
                self.assertIsNotNone(unit.select_one(f'[data-write="w{no}"][data-entry]'))
                self.assertIsNotNone(
                    unit.select_one(f'a[data-file="examples/deepinfer/w{no}.json"]')
                )
                self.assertIsNotNone(
                    unit.select_one('a[data-file="labs/deepinfer_lab.py"][data-line]')
                )
                self.assertIsNotNone(
                    unit.select_one(
                        'a[href*="github.com/deepseek-ai/DeepInfer/blob/"][href*="#L"]'
                    )
                )
                self.assertIn(f"python3 labs/deepinfer_lab.py {no}", unit.get_text())

    def test_timecodes_are_disjoint_and_fit_each_session(self):
        self.assertTrue("diClips" in self.data)
        clips = self.data["diClips"]
        self.assertEqual(len({c["id"] for c in clips}), 9)
        times = []
        for c in clips:
            start = int(parse_qs(urlparse(c["href"]).query)["t"][0])
            times.append((start, start + c["seconds"]))
        self.assertEqual(
            sorted(times),
            [
                (2603, 3291),
                (3291, 3900),
                (3900, 4426),
                (4426, 5190),
                (5190, 5744),
                (5744, 6224),
                (6224, 6707),
                (7207, 7785),
                (7785, 8212),
            ],
        )
        for no in range(8, 13):
            seconds = sum(c["seconds"] for c in clips if c["week"] == f"w{no:02}")
            self.assertTrue(0 < seconds <= 25 * 60)
