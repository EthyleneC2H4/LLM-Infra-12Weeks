"""The new module must stay small, navigable and auditable when opened offline."""

import ast
import base64
import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
CASES = {"fa4": "06", "fsdp": "07", "moe": "08", "roll": "04", "rag": "11", "pd": "12"}


class FrontierReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.find(id="localdata").string)

    def test_shortcuts_keep_the_original_course_budgets(self):
        for origin in ("home", "nav", "resources", "videos", "labs"):
            self.assertIsNotNone(self.book.select_one(f'#{origin} a[href="#frontier"]'), origin)
        self.assertEqual(len(self.book.select("[data-frontier-check]")), len(CASES))
        self.assertEqual(len(self.book.select("#frontier [data-check]")), 0)
        self.assertEqual(len(self.data["clips"]), 36)
        self.assertEqual(len(self.book.select(".lesson-end [data-check]")), 48)
        for topic, week in CASES.items():
            with self.subTest(topic=topic):
                self.assertIsNotNone(
                    self.book.select_one(f'#w{week} a[href="#frontier-{topic}"]')
                )
                unit = self.book.select_one(f'#frontier [data-paper="{topic}"]')
                self.assertIsNotNone(unit.select_one(f"h2#frontier-{topic} + .knowledge"))
                self.assertIsNotNone(unit.select_one(f'[data-write="w{week}"][data-entry]'))
                self.assertIsNotNone(unit.select_one(f'a[href="#w{week}-extra"]'))
                self.assertIn(len(unit.select("details")), (2, 3))
                self.assertFalse(unit.select("details[open]"))
                self.assertEqual(len(unit.select("button[data-scenario]")), 3)
                for tag in unit.select("[data-concept]"):
                    self.assertIn(
                        "frontier-" + topic, self.data["concepts"][tag["data-concept"]]["links"]
                    )

    def test_diagram_numbers_link_to_the_same_units_as_the_questions(self):
        for lane in self.book.select("#paper-map .paper-lane"):
            questions = lane.select("a[data-frontier-link]")
            spots = lane.select(".paper-spot")
            self.assertEqual(
                sorted(a["href"] for a in spots), sorted(a["href"] for a in questions)
            )
            for spot in spots:
                self.assertTrue(spot["aria-label"])
                self.assertIsNotNone(self.book.select_one(spot["href"]))
            raw = base64.b64decode(lane.img["src"].split(",", 1)[1])
            self.assertNotIn(b"--5", raw)
        for topic in CASES:
            unit = self.book.select_one(f'[data-paper="{topic}"]')
            self.assertTrue(unit.select_one(".paper-answer p").get_text(strip=True))
            self.assertNotIn("`", unit.get_text())

    def test_paper_links_resolve_to_figures_and_fixed_code(self):
        units = self.book.select("#frontier [data-paper]")
        self.assertEqual(len(units), 6)
        for unit in units:
            with self.subTest(topic=unit["data-paper"]):
                hrefs = [a["href"] for a in unit.select('a[href^="https://"]')]
                pdf = [link for link in hrefs if "#page=" in link]
                self.assertGreaterEqual(len(set(pdf)), 2)
                self.assertTrue(any("youtube.com/watch?" in h for h in hrefs))
                code = [h for h in hrefs if "github.com/" in h and "/blob/" in h]
                self.assertTrue(code)
                for url in code:
                    parts = re.search(r"/blob/[0-9a-f]{40}/.*#L(\d+)-L(\d+)$", url)
                    self.assertIsNotNone(parts, url)
                    self.assertLessEqual(int(parts[1]), int(parts[2]))

    def test_github_code_and_output_links_match_the_offline_reader(self):
        text = (ROOT / "Frontier.md").read_text(encoding="utf-8")
        for key in CASES:
            unit = self.book.select_one(f'[data-paper="{key}"]')
            section = text.split(f'<a name="{key}"></a>')[1].split("<a name=")[0]
            for path in ("labs/frontier.py", "examples/frontier/cases.json"):
                with self.subTest(topic=key, path=path):
                    tags = unit.select(f'a[data-file="{path}"]')
                    self.assertEqual(len(tags), 1 if path.endswith(".py") else 4)
                    for tag in tags:
                        self.assertIn(f"({path}#L{tag['data-line']})", section)

    def test_the_illustrations_and_actual_implementations_are_bundled(self):
        files = self.data["files"]
        self.assertIn("labs/frontier.py", list(files))
        source = files["labs/frontier.py"]
        defs = {
            n.name: ast.get_source_segment(source, n)
            for n in ast.parse(source).body
            if isinstance(n, ast.FunctionDef)
        }
        samples = json.loads(files["examples/frontier/cases.json"])
        for topic in CASES:
            unit = self.book.select_one(f'[data-paper="{topic}"]')
            with self.subTest(topic=topic):
                figures = unit.select(".paper-figure img, .paper-output img")
                self.assertEqual(len(figures), 4)
                self.assertEqual(len({img["src"] for img in figures}), 4)
                for img in figures:
                    self.assertTrue(img["alt"])
                    prefix, raw = img["src"].split(",", 1)
                    self.assertEqual(prefix, "data:image/svg+xml;base64")
                    svg = ElementTree.fromstring(base64.b64decode(raw))
                    self.assertTrue(svg.tag.endswith("svg"))
                    self.assertFalse(svg.findall(".//{*}image") + svg.findall(".//{*}script"))
                local = unit.select_one('a[data-file="labs/frontier.py"][data-line]')
                func = source.splitlines()[int(local["data-line"]) - 1].split("(")[0].split()[1]
                snippet = unit.select_one("pre code.language-python")
                self.assertEqual(snippet.select_one(".paper-function").get_text(), defs[func])
                calls = [f"print({row['call']})" for row in samples[topic]]
                self.assertEqual(snippet.get_text(), defs[func] + "\n\n" + calls[0])
                self.assertEqual(
                    [button["data-call"] for button in unit.select("[data-scenario]")], calls
                )
                self.assertIn(f"python3 labs/frontier.py {topic}", unit.get_text())
                report = unit.select_one(
                    '.paper-all[data-file="examples/frontier/cases.json"][data-line]'
                )
                index = int(report["data-line"]) - 1
                self.assertEqual(
                    files[report["data-file"]].splitlines()[index].strip(), f'"{topic}": ['
                )
                self.assertEqual(len(unit.select(".paper-output")), len(samples[topic]))
        self.assertFalse(self.book.select('#frontier iframe, #frontier img[src^="http"]'))

    def test_tutorial_joins_the_figure_to_the_source_and_all_three_outputs(self):
        files = self.data["files"]
        report = files["examples/frontier/cases.json"]
        samples = json.loads(report)
        for key in CASES:
            unit = self.book.select_one(f'[data-paper="{key}"]')
            with self.subTest(key=key):
                self.assertTrue(unit.select_one('.paper-figure a[href*="#page="]'))
                self.assertTrue(unit.select_one('.paper-reading a[href*="#page="]'))
                self.assertTrue(unit.select_one('.paper-implementation a[href*="/blob/"]'))
                commands = unit.select("[data-paper-command]")
                self.assertEqual([node["data-paper-command"] for node in commands], ["0", "1", "2"])
                self.assertFalse(commands[0].has_attr("hidden"))
                lines = unit.select(".paper-function [data-trace-line]")
                self.assertEqual(len(lines), 3)
                for i, line in enumerate(lines):
                    self.assertIn(line.get_text().strip(), files["labs/frontier.py"])
                    self.assertEqual(
                        line.has_attr("data-current-line"), line["data-trace-line"] == "0"
                    )
                expected = {
                    "moe": "idle_ms",
                    "roll": "overhead",
                    "rag": "same_header",
                    "pd": "min(",
                    "fsdp": "aligned",
                    "fa4": "old_scale",
                }
                self.assertIn(
                    expected[key], unit.select_one('[data-trace-line="2"]').get_text()
                )
                buttons = unit.select(".paper-predict [data-guess]")
                self.assertEqual(len(buttons), 3)
                self.assertEqual(sum(btn.has_attr("data-correct") for btn in buttons), 1)
                self.assertLess(
                    str(unit).index("paper-predict"), str(unit).index("paper-output")
                )
                for i, (frame, sample) in enumerate(
                    zip(unit.select(".paper-output"), samples[key], strict=True), 1
                ):
                    self.assertTrue(frame.img["alt"])
                    link = frame.select_one('a[data-file="examples/frontier/cases.json"]')
                    index = int(link["data-line"]) - 1
                    lines = report.splitlines()
                    self.assertIn('"' + link["data-result"] + '":', lines[index])
                    owner = next(s for s in reversed(lines[:index]) if '"call":' in s)
                    self.assertIn(sample["call"], owner)
                    self.assertIn(f"python3 labs/frontier.py {key} --case {i}", unit.get_text())

    def test_paper_and_teaching_baselines_are_explicit(self):
        text = (ROOT / "Frontier.md").read_text()
        for term in (
            "18.64 ÷ 12.27",
            "1.52",
            "3.96 ÷ 3.07",
            "2.18",
            "22 ms",
            "3、5、12",
            "C6",
            "16/19",
            "local_units",
            "1.1 个百分点",
        ):
            self.assertIn(term, text, term)
            self.assertIn(term, self.book.find(id="frontier").get_text(), term)
