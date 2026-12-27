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

    def test_each_pause_is_inside_the_assigned_interval_and_leads_to_code(self):
        expected = [2999, 5001, 4288, 6511, 5495, 3714, 6035, 7527, 7996]
        clips = self.book.select("#deepinfer .di-videos .clip")
        self.assertEqual(len(clips), len(expected))
        for item, second in zip(clips, expected, strict=True):
            with self.subTest(second=second):
                cue = item.select_one(".di-cue")
                self.assertIsNotNone(cue)
                anchor = cue.select_one("a.di-pause")
                self.assertEqual(int(parse_qs(urlparse(anchor["href"]).query)["t"][0]), second)
                self.assertIsNotNone(cue.select_one('a[href*="/DeepInfer/blob/"][href*="#L"]'))
                self.assertIsNotNone(cue.select_one('a[href^="#deepinfer-lab"]'))
                exercise = self.book.select_one(cue.select_one("a.di-try")["href"])
                self.assertEqual(exercise["data-di-question"], item["data-clip-key"])
                self.assertIsNotNone(exercise.select_one(".di-premise"))
                self.assertEqual(len(exercise.select("[data-di-choice]")), 3)
                self.assertEqual(len(exercise.select('[data-correct="true"]')), 1)
                answer = exercise.find_next_sibling("details", class_="di-reading")
                self.assertFalse(answer.has_attr("open"))
                self.assertIsNotNone(answer.select_one(".di-replay"))
                next_links = answer.find_next_sibling("div", class_="di-handoff")
                self.assertIsNotNone(next_links)
                self.assertEqual(next_links.a["href"], anchor["href"])
                self.assertEqual(
                    next_links.select_one("[data-di-advance]")["data-di-advance"],
                    item["data-clip-key"],
                )

    def test_every_displayed_command_highlights_its_exact_result(self):
        path = "examples/deepinfer/walkthrough.json"
        rows = self.data["files"][path].splitlines()
        commands = []
        shown = set()
        for question in self.book.select("#deepinfer .di-prediction"):
            block = question.find_next_sibling("div", class_="cmd")
            batch = block.code.get_text(strip=True).splitlines()
            commands.extend(batch)
            controls = block.find_next_sibling("details").select(f'[data-file="{path}"]')
            keys = {rows[int(a["data-line"]) - 1].strip() for a in controls}
            self.assertEqual(keys, {'"' + cmd + '": {' for cmd in batch})
            shown.update(keys)
        self.assertEqual(len(shown), 20)
        self.assertEqual(commands, list(json.loads(self.data["files"][path])))

    def test_only_the_assigned_checkout_can_open_in_the_local_editor(self):
        links = self.book.select('#deepinfer a[href*="/DeepInfer/blob/"]')
        self.assertTrue(any("/9bd9cf2" in a["href"] for a in links))
        for link in links:
            self.assertEqual(link.has_attr("data-di-local"), "/cdd32f0" in link["href"])

    def test_each_chapter_poses_the_problem_before_play_and_hides_the_answer(self):
        for part in self.book.select(".di-unit"):
            with self.subTest(unit=part["data-di-unit"]):
                video = part.select_one(".di-videos")
                self.assertIsNotNone(video.find_previous_sibling("p", class_="di-question"))
                task = part.select_one(".di-prediction")
                self.assertIsNotNone(task)
                self.assertEqual(len(task.select("button[data-di-choice]")), 3)
                self.assertIsNotNone(task.find_next_sibling("div", class_="cmd"))
                self.assertFalse(part.select_one(".di-reading").has_attr("open"))
                self.assertIsNotNone(part.select_one(".di-reading code"))
