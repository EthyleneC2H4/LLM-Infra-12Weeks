"""Validate the figures in the reader and their standalone GitHub equivalents."""

import csv
import json
import math
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class ConceptArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.reader.select_one("#localdata").string)
        cls.md = (ROOT / "topics.md").read_text(encoding="utf-8")
        cls.files = ROOT / "guide/figures/concepts"

    def test_all_keys_have_their_own_picture_in_both_editions(self):
        concepts = self.data["concepts"]
        self.assertEqual(len(concepts), 84)
        self.assertEqual(len(self.data["domains"]), 10)
        self.assertEqual(set(concepts), {p.stem for p in self.files.glob("*.svg")})
        self.assertEqual(len(self.reader.select("template[data-k-image]")), len(concepts))
        self.assertIsNotNone(self.reader.select_one("#recall-card #k-figure"))
        self.assertIsNotNone(self.reader.select_one("#k-zoom[aria-controls=k-figure]"))
        unique = set()
        for key, info in concepts.items():
            with self.subTest(key=key):
                self.assertIn(f"[{info['label']}](guide/figures/concepts/{key}.svg)", self.md)
                template = self.reader.find(id="k-img-" + key)
                self.assertEqual(template["data-k-image"], key)
                svg = template.svg
                self.assertEqual(svg["role"], "img")
                self.assertTrue(svg["aria-label"] and svg["data-answer-label"])
                self.assertNotEqual(svg["aria-label"], svg["data-answer-label"])
                self.assertGreaterEqual(
                    len(svg.select("rect, path, circle, line, polyline, polygon")), 3
                )
                self.assertTrue(svg.select_one(".kd-before"))
                self.assertTrue(svg.select_one(".kd-after"))
                self.assertFalse(
                    svg.select(
                        "script, image, foreignObject, use, [href], [onclick], [onload], [id]"
                    )
                )
                self.assertNotIn(
                    "http:", str(svg).replace('xmlns="http://www.w3.org/2000/svg"', "")
                )
                unique.add(tuple(t.string for t in svg.select("text")))
                file = ET.parse(self.files / (key + ".svg")).getroot()
                self.assertTrue(file.tag.endswith("svg"))
                self.assertIn(info["label"], file.findtext("{*}title"))
                self.assertFalse(file.findall(".//{*}script") + file.findall(".//{*}image"))
                header = [t.text for t in file.findall("./{*}text")]
                self.assertEqual(header, [info["label"], self.data["domains"][info["field"]]])
                printed = [
                    t.text for t in file.find('{*}g[@class="kd-sheet"]').findall(".//{*}text")
                ]
                checked = [
                    t.string
                    for t in svg.select("text")
                    if not t.find_parent(class_="kd-before")
                ]
                self.assertEqual(printed, checked)
        self.assertEqual(len(unique), len(concepts))

    def test_critical_examples_match_the_course_records(self):
        def result(path):
            r = json.loads((ROOT / "examples" / path).read_text())
            return r.get("result", r)

        def visible(key):
            root = ET.parse(self.files / (key + ".svg"))
            return " ".join(t.text or "" for t in root.findall(".//{*}text"))

        kv = result("w09/w09-base.json")
        self.assertIn(str(sum(kv["cache_lengths"])), visible("kv"))
        self.assertIn(str(kv["prompt_tokens"]), visible("kv"))
        self.assertIn(str(result("w01/qwen-en.json")["q_heads"]), visible("gqa"))
        self.assertIn(str(result("w03/w03-base.json")["leaked_ids_before"]), visible("dedup"))
        self.assertIn(str(result("w11/w11-base.json")["continuous"]["ticks"]), visible("batch"))
        with (ROOT / "examples/w12/w12-cached-raw.csv").open() as raw:
            rows = [
                r
                for r in csv.DictReader(raw)
                if (r["run"], r["input_tokens"], r["concurrency"]) == ("1", "64", "4")
            ]
        for k in ("ttft_ms", "queue_ms"):
            r = sorted(rows, key=lambda row: float(row[k]))[math.ceil(0.95 * len(rows)) - 1]
            self.assertIn(r["request"], visible("p95"))
            self.assertIn(f"{float(r[k]):.3f}", visible("p95"))
        for key, val in {
            "cuda": "21",
            "accum": "64",
            "weighting": "2.5",
            "rloo": "0.75",
            "fp4": "68",
            "swa": "144",
            "yoco": "140",
            "accept": "50%",
            "paged": "2",
            "packing": "8",
            "cp": "4",
            "softmax": "0.0498",
        }.items():
            self.assertIn(val, visible(key), key)

    def test_numeric_illustrations_link_to_matching_offline_records(self):
        sources = {
            key: entry["evidence"]
            for key, entry in self.data["concepts"].items()
            if entry.get("evidence")
        }
        self.assertGreaterEqual(len(sources), 30)
        for key, links in sources.items():
            row = next(line for line in self.md.splitlines() if f'<a name="{key}"></a>' in line)
            for ref in links:
                path = ref["path"]
                self.assertIn(f"[{ref['label']}]({path}#L{ref['line']})", row)
                lines = self.data["files"][path].splitlines()
                self.assertTrue(1 <= ref["line"] <= len(lines))
                if key == "p95":
                    self.assertTrue(
                        lines[ref["line"] - 1].startswith(
                            "1,64,4,True," + ref["label"].split()[-1] + ","
                        )
                    )
        data = json.loads(self.data["files"]["examples/w01/qwen-spaces.json"])["sample"]
        self.assertEqual([r["text"] for r in data], ["hello world", "hello  world"])
        self.assertEqual(
            [r["raw_token_ids"] for r in data], [[14990, 1879], [14990, 220, 1879]]
        )
