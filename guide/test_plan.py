"""Check the learning budget, blind trials, and one-change comparisons in the built reader."""

import json
import re
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class CoursePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.select_one("#localdata").string)

    def test_six_hours_leave_time_to_think_even_during_long_videos(self):
        for week in self.data["weeks"]:
            slug = "w" + week["no"]
            with self.subTest(week=slug):
                lessons = self.book.select(f"#{slug} h2.lesson")
                actual = [
                    int(re.search(r"\d+", h.find_all("small")[-1].get_text())[0])
                    for h in lessons
                ]
                self.assertEqual(sum(actual), 360)
                self.assertGreaterEqual(actual[2], 85)
                self.assertGreaterEqual(actual[3], 80)
                for letter, budget in zip("AB", actual[:2], strict=True):
                    length = sum(
                        c["seconds"]
                        for c in self.data["clips"]
                        if c["week"] == slug and c["lesson"] == letter
                    )
                    self.assertGreaterEqual(
                        budget * 60 - length,
                        12 * 60,
                        slug + letter + " 没有给暂停和复述留足 12 分钟",
                    )
                self.assertEqual(week.get("minutes"), actual)

    def test_readme_shortcuts_keep_their_section_inside_the_offline_reader(self):
        shortcuts = {
            a.get_text(strip=True): a["href"] for a in self.book.select("#home .more a[href]")
        }
        for title, target in [
            ("第 1 周变式", "w01-transfer"),
            ("训练验收", "review-gate1"),
            ("系统验收", "review-gate2"),
            ("结业模板", "review-report"),
        ]:
            self.assertEqual(shortcuts[title], "#" + target)
            self.assertIsNotNone(self.book.find(id=target))

    def test_activities_have_a_concrete_retry_and_a_hidden_reference(self):
        for i in range(1, 13):
            w = f"w{i:02}"
            with self.subTest(week=w):
                page = self.book.find(id=w)
                warm = page.select_one("details.bridge")
                self.assertIsNotNone(warm)
                self.assertIsNotNone(warm.select_one("a[href]"))
                self.assertFalse(warm.has_attr("open"))
                trial = page.select_one(f"details#{w}-transfer")
                self.assertIsNotNone(trial)
                self.assertIsNotNone(trial.select_one(".cmd .copy"))
                self.assertIsNotNone(trial.select_one(f'[data-entry="{w}-transfer"]'))
                self.assertIsNotNone(trial.select_one('details a[href^="examples/"]'))
                self.assertIsNotNone(page.select_one(f"details#{w}-extra a[href]"))
                self.assertEqual(len(page.select(".lesson-end")), 4)
                self.assertIsNotNone(page.select_one(f'[data-hours="{w}"]'))

    def test_week_table_and_practice_budgets_agree_with_the_actual_lessons(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for week in self.data["weeks"]:
            no = week["no"]
            with self.subTest(week=no):
                line = next(x for x in readme.splitlines() if x.startswith(f"| {no} |"))
                self.assertEqual(
                    [int(x) for x in line.split("|")[6].split("/")], week["minutes"]
                )
                self.assertIn(week["transfer"], line)
                for index, letter in enumerate("CD", 2):
                    heading = self.book.find(id="w" + no + letter)
                    paragraph = heading.find_next_sibling("p").get_text()
                    chunks = [int(m) for m in re.findall(r"(\d+) 分钟", paragraph)]
                    self.assertEqual(sum(chunks), week["minutes"][index], paragraph)
                for section in ("transfer", "deepening"):
                    panel = self.book.select_one(f"#w{no} details.{section}")
                    chunks = [
                        int(m)
                        for paragraph in panel.find_all("p", recursive=False)
                        for m in re.findall(
                            r"(\d+) 分钟",
                            paragraph.strong.get_text() if paragraph.strong else "",
                        )
                    ]
                    self.assertEqual(sum(chunks), 60, (section, chunks))

    def test_one_variable_per_core_comparison(self):
        expected = [
            "number",
            "lr",
            "reset_opt",
            "rank",
            "tile",
            "tile",
            "uneven",
            "parts",
            "prompt",
            "bits",
            "slots",
            "no_cache",
        ]
        for i, (field, week) in enumerate(zip(expected, self.data["weeks"], strict=True), 1):
            w = f"w{i:02}"
            lab = week["lab"]
            reports = [
                json.loads(self.data["files"][f"examples/{w}/{name}"])
                for name in lab["filenames"]
            ]
            baseline = reports[0]["params"]
            for j, report in enumerate(reports[1:], 1):
                with self.subTest(week=w, other=j):
                    params = report["params"]
                    diff = {
                        k
                        for k in set(baseline) | set(params)
                        if params.get(k) != baseline.get(k)
                    }
                    self.assertEqual(diff, {"block" if (i, j) == (11, 2) else field})
                    self.assertEqual(report["week"], i)
                    self.assertEqual(
                        reports[0]["result"].get("seed"), report["result"].get("seed")
                    )
