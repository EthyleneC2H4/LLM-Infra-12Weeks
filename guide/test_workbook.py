"""The compact diagrams, source code, course handoffs and Jupyter cells agree."""

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

import mini_examples as mini
from bs4 import BeautifulSoup
from workbook import CLIPS, READINGS, examples, line_number, notebook

ROOT = Path(__file__).resolve().parents[1]


class WorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.find(id="localdata").string)

    def test_links_are_bidirectional_and_precise(self):
        self.assertEqual(len(self.book.select("#figures .exercise-title")), 12)
        self.assertEqual(len(self.book.select(".reading-demo")), 12)
        for no, item in READINGS.items():
            with self.subTest(week=no):
                target = f"w{no}-figure"
                panel = self.book.find(id=target)
                self.assertFalse(panel.has_attr("open"))
                self.assertIsNotNone(
                    self.book.select_one(f'#figures a[href="#{target}"]')
                )
                self.assertIn("#", item.link)
                self.assertIsNotNone(
                    panel.select_one(f'a[href="{item.link}"][target="_blank"]')
                )
                self.assertIsNotNone(
                    panel.select_one(f'a[href="notebooks/{no}.ipynb"][download]')
                )
                for key in item.tags:
                    self.assertIn(target, self.data["concepts"][key]["links"])
                    self.assertIsNotNone(panel.select_one(f'[data-concept="{key}"]'))
                source = panel.select_one("a[data-file]")
                self.assertEqual(source["data-file"], f"labs/{item.source}.py")
                self.assertEqual(int(source["data-line"]), line_number(item))
                clip = self.book.select_one(f'.clip[data-clip-key="{CLIPS[no]}"]')
                self.assertEqual(clip.select_one(".see-figure")["href"], "#" + target)
                self.assertIsNotNone(panel.select_one(f'a[href="#{clip["id"]}"]'))
                self.assertIsNotNone(panel.select_one(f'a[href="#w{no}-C"]'))
                self.assertEqual(
                    panel.select_one("[data-entry]")["data-feedback"], item.check
                )
                self.assertEqual(len(panel.select("[data-input]")), len(item.cases))
                self.assertEqual(len(panel.select("[data-plot]:not([hidden])")), 1)

    def test_all_notebooks_run_and_match_the_displayed_outputs(self):
        for no, item in READINGS.items():
            with self.subTest(week=no):
                raw = (ROOT / "notebooks" / f"{no}.ipynb").read_text(encoding="utf-8")
                self.assertEqual(raw, notebook(no, item, self.data["clips"]))
                self.assertEqual(raw, self.data["notebooks"][no + ".ipynb"])
                cells = json.loads(raw)["cells"]
                clip = self.book.select_one(f'.clip[data-clip-key="{CLIPS[no]}"]')
                intro = "".join(cells[0]["source"])
                self.assertIn(clip.select_one(".video-link")["href"], intro)
                self.assertIn("#" + clip["id"], intro)
                self.assertIn(clip.select_one(".timing").get_text(), intro)
                self.assertIn(item.check, "".join(cells[-1]["source"]))
                source = [c for c in cells if c["cell_type"] == "code"]
                # Only execute freshly verified course cells in an isolated Python process.
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        "-c",
                        "\n".join("".join(c["source"]) for c in source),
                    ],
                    text=True,
                    capture_output=True,
                    timeout=8,
                    check=True,
                )
                values = list(examples(item))
                self.assertEqual(
                    proc.stdout.splitlines(), [row["output"] for row in values]
                )
                panel = self.book.find(id=f"w{no}-figure")
                templates = panel.select("template[data-mini-value]")
                for code, value, record in zip(
                    source[1:], values, templates, strict=True
                ):
                    self.assertEqual(
                        code["outputs"][0]["text"], [value["output"] + "\n"]
                    )
                    self.assertEqual(record["data-output"], value["output"])
                    self.assertEqual(record.string, value["call"])

    def test_examples_against_hand_calculations(self):
        self.assertEqual(mini.shift(5)[-2:], ("=", "0"))
        self.assertEqual(mini.accumulate(False), [1, 3, 4])
        self.assertEqual(mini.accumulate(True), [1, 2, 1])
        self.assertEqual(mini.resume(2), [1, 0.72, 0.368])
        self.assertEqual(mini.supervise(5)[1:], ("·····2804;", 5))
        self.assertEqual(mini.footprint(2)[-1], 720384)
        for score in (1, 2, 5, 12):
            direct = (10 * math.exp(2) + 20 * math.exp(score)) / (
                math.exp(2) + math.exp(score)
            )
            self.assertAlmostEqual(mini.online_softmax(score)[-1], direct, places=4)
        self.assertEqual(mini.split(2), (6, 2, 2.5))
        self.assertEqual(mini.route("0" * 13 + "123"), ([13, 1, 1, 1], 3.25))
        self.assertEqual(mini.cache(5), (10, 7680))
        self.assertEqual(mini.quantize(4)[1:], (1, 0.285714, 0.035714))
        self.assertEqual(mini.admit(1), (7, 2, 5))
        self.assertEqual(mini.admit(6), (7, 7, 0))
        self.assertEqual(mini.latency(12), ([20, 23, 26, 29, 32], 20, 3))
