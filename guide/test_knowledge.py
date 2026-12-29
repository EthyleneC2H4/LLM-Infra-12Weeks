"""知识标签的覆盖、语义和跳转路径。只读生成的指南，不读取个人笔记。"""

import json
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class KnowledgeLabels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.find(id="localdata").string)

    def test_every_lesson_and_optional_session_begins_with_a_short_label_row(self):
        headers = self.book.select(".lesson, .q-unit > h2, .di-unit > h2")
        self.assertEqual(len(headers), 57)
        for heading in headers:
            with self.subTest(lesson=heading["id"]):
                strip = heading.find_next_sibling()
                self.assertIn("knowledge", strip.get("class", []))
                self.assertIsNotNone(strip.select_one("a.k-domain"))
                terms = strip.select("a[data-concept]")
                self.assertIn(len(terms), (2, 3))
                self.assertEqual(len({t["href"] for t in terms}), len(terms))
        for week in self.data["weeks"]:
            no = week["no"]
            for key in ("w" + no, "s" + no):
                self.assertIsNotNone(self.book.select_one(f"#{key} h1 + .knowledge"))
            for key in ("transfer", "deepening"):
                self.assertIsNotNone(self.book.select_one(f"#w{no} details.{key} > .knowledge"))

    def test_video_tags_follow_the_segment_and_are_identical_in_the_schedule(self):
        rows = {r["data-video-row"]: r for r in self.book.select(".vids [data-video-row]")}
        segments = self.book.select("li[data-clip-key]")
        self.assertEqual(len(segments), 55)

        def tags(el):
            return [a.get_text(strip=True) for a in el.select("[data-concept]")]

        for clip in segments:
            key = clip["data-clip-key"]
            with self.subTest(clip=key):
                self.assertIn(len(tags(clip)), (1, 2))
                self.assertNotIn("data-concept", clip.select_one(".video-link").attrs)
                if key in rows:
                    self.assertEqual(tags(rows[key]), tags(clip))
        self.assertIn("下一词预测", tags(self.book.find(id="w01-v1")))
        self.assertIn("自注意力", tags(self.book.find(id="w02-v1")))

    def test_a_concept_has_one_question_and_leads_back_to_the_right_courses(self):
        catalog = self.data.get("concepts", {})
        self.assertIn("kv", list(catalog))
        self.assertIsNotNone(self.book.select_one('#nav a[href="#topics"]'))
        self.assertIsNotNone(self.book.select_one('#home a[href="#topics"]'))
        self.assertIsNotNone(self.book.select_one("dialog#recall-card[aria-labelledby]"))
        used = set()
        ids = {el["id"] for el in self.book.select("[id]")}
        for link in self.book.select("article:not(#topics) a[data-concept]"):
            key = link["data-concept"]
            used.add(key)
            self.assertEqual(link.get_text(strip=True), catalog[key]["label"])
            self.assertEqual(link["href"], "#topics-" + key)
            self.assertEqual(link["aria-haspopup"], "dialog")
        self.assertEqual(used, set(catalog))
        for key, card in catalog.items():
            self.assertTrue(card["ask"].endswith("？"), key)
            self.assertTrue(card["answer"] and card["links"], key)
            self.assertIn("topics-" + key, ids)
            for route in card["links"]:
                self.assertIn(
                    route.replace("-", "")
                    if route.startswith("w") and route.endswith(("-A", "-B", "-C", "-D"))
                    else route,
                    ids,
                )
        for key, locations in {
            "kv": ["w09-C", "qwen-1", "deepinfer-09"],
            "lora": ["w04-C", "qwen-3"],
            "ttft": ["w12-C", "deepinfer-12"],
            "mask": ["w04-D", "qwen-3"],
        }.items():
            self.assertTrue(set(locations) <= catalog[key]["links"].keys(), key)

    def test_landing_pages_and_backups_keep_core_ids_independent(self):
        self.assertEqual(len(self.book.select("#home .topic .route-keywords")), 12)
        for entry in self.book.select("#home .topic"):
            self.assertIsNotNone(entry.select_one('a[href="#w' + entry["data-week"] + '"]'))
            self.assertIsNotNone(entry.select_one(".route-keywords [data-concept]"))
            self.assertIsNone(entry.select_one("a a"))
        self.assertEqual(len(self.book.select("#topics [data-check]")), 0)
        self.assertEqual(len(self.book.select(".lesson-end [data-check]")), 48)
        self.assertEqual(len(self.data["clips"]), 36)
        self.assertEqual(len(self.data["diClips"]), 9)
        self.assertEqual(len(self.data["qwenClips"]), 10)

    def test_cards_have_actions_for_the_actual_lab_and_each_coding_exercise(self):
        terms = self.data["concepts"]
        self.assertIsNotNone(self.book.select_one('#notebook a[href="#topics-saved"]'))
        for no, key in enumerate(["sampling", "weighting", "mask", "rloo"], 1):
            target = f"qwen-task{no}"
            self.assertIsNotNone(
                self.book.select_one(f'#{target} > .knowledge [data-concept="{key}"]')
            )
            self.assertIn(target, terms[key]["links"])
        for key, route in [
            ("kv", "qwen-do1b"),
            ("swa", "deepinfer-lab3900"),
            ("cpt", "qwen-2"),
            ("pretrain", "w03"),
            ("rlhf", "w04-v1"),
            ("stack", "w01-v2"),
        ]:
            self.assertIn(route, terms[key]["links"])
        for label in self.book.select("#resources td a[data-concept]"):
            self.assertIn(
                label.find_parent("tr")["id"], terms[label["data-concept"]]["resources"]
            )
