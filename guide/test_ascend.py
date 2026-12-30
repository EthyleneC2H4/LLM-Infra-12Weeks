"""Validate the seven engineering exercises against the files available to a new reader."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from ascend_page import JOBS
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class AscendGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.soup = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.soup.find(id="localdata").string)
        cls.section = cls.soup.find(id="ascend")
        cls.info = cls.data["ascend"]

    def test_every_week_and_track_has_a_path(self):
        self.assertEqual(len(self.info["tracks"]), 4)
        self.assertEqual(len(self.info["jobs"]), 7)
        visited = set()
        for _, _, path in self.info["tracks"].values():
            self.assertEqual(path[0], "align")
            self.assertTrue(3 <= len(path) <= 4)
            self.assertEqual(len(path), len(set(path)))
            visited.update(path)
        self.assertEqual(visited, set(self.info["jobs"]))
        for page in ("home", "nav", "labs", "resources", "videos", "evidence"):
            self.assertIsNotNone(
                self.soup.select_one(f'#{page} a[href="#ascend"]'), page
            )
        for week in self.data["weeks"]:
            slug = "w" + week["no"]
            task = week["ascend"]["id"]
            self.assertIn(task, visited)
            link = self.soup.select_one(f"#{slug} .as-week-focus a")
            self.assertEqual(link["href"], "#ascend-" + task)
            self.assertEqual(link.find_previous("h2")["id"], slug + "C")
            self.assertIsNotNone(
                self.section.select_one(f'.as-weeks a[href="#{slug}-C"]')
            )
            self.assertEqual(sum(week["minutes"]), 360)
        self.assertFalse(self.section.select("[data-check]"))
        self.assertEqual(len(self.soup.select(".lesson-end [data-check]")), 48)

    def test_evidence_is_clickable_and_reproducible(self):
        saved = self.data["files"]["examples/ascend/cases.json"]
        result = subprocess.check_output(
            [sys.executable, "-I", str(ROOT / "labs/ascend.py"), "all"], text=True
        )
        self.assertEqual(json.loads(saved), json.loads(result))
        cases = json.loads(saved)
        self.assertEqual(list(cases), list(self.info["jobs"]))
        for key, job in self.info["jobs"].items():
            with self.subTest(task=key):
                unit = self.section.select_one(f'[data-asc-unit="{key}"]')
                self.assertIsNotNone(unit.select_one("h2 + .knowledge .k-domain"))
                self.assertTrue(
                    unit.select_one(".as-video a")["href"].startswith(
                        (
                            "https://www.youtube.com/watch",
                            "https://www.bilibili.com/video/",
                        )
                    )
                )
                self.assertIn(
                    f"python3 labs/ascend.py {key}",
                    unit.select_one(".cmd code").get_text(),
                )
                self.assertTrue(
                    unit.select_one(f'[data-entry="w{job["week"]}-asc-{key}"]')[
                        "data-feedback"
                    ]
                )
                self.assertIsNotNone(unit.select_one(".as-command-title [data-root]"))
                self.assertEqual(len(unit.select("[data-asc-case]")), 3)
                self.assertEqual(len(unit.select("[data-asc-result]:not([hidden])")), 1)
                for record, link in zip(
                    cases[key], unit.select(".as-raw"), strict=True
                ):
                    line = int(link["data-line"]) - 1
                    snippet = saved.splitlines()[line].strip().rstrip(",")
                    metric = JOBS[key].metrics[0][0]
                    self.assertEqual(
                        json.loads("{" + snippet + "}"), {metric: record[metric]}
                    )
                self.assertIsNotNone(
                    unit.select_one('a[href*="github.com/"][href*="/blob/"]')
                )
        for ref in self.section.select('.as-unit a[href*="/blob/"]'):
            self.assertRegex(ref["href"], r"/blob/[0-9a-f]{40}/.+#L\d+-L\d+$")
        for link in self.section.select("a[data-line]"):
            source = self.data["files"][link["data-file"]].splitlines()
            self.assertTrue(1 <= int(link["data-line"]) <= len(source))
        self.assertEqual(
            self.section.select_one('a[data-line="261"]')["data-file"],
            "examples/w12/w12-cached-raw.csv",
        )

    def test_slo_controls_use_the_same_measured_requests_as_python(self):
        for limit in (5, 6, 9):
            result = subprocess.check_output(
                [
                    sys.executable,
                    str(ROOT / "labs/ascend.py"),
                    "measure",
                    "--ttft",
                    str(limit),
                ],
                text=True,
            )
            for row, window in zip(json.loads(result), self.info["slo"], strict=True):
                self.assertEqual(len(window["times"]), 192)
                count = sum(
                    first <= limit and tail is not None and tail <= 0.3
                    for first, tail in window["times"]
                )
                self.assertEqual(row["hits"], count)
                self.assertEqual(row["goodput"], round(count / window["seconds"], 2))

    def test_source_lines_stay_at_the_intended_decisions(self):
        targets = {
            "本地训练一步": "def step(",
            "客户端时间戳": "first = (times[0]",
            "逐条判定": "hits +=",
            "并发 4 的 P99 请求": "2,64,4,True,3,",
            "读回阈值": "margin = full",
            "事件递推": "p_free += 8",
            "两进程梯度权重": "share = len(x)",
            "尾块保护": "def tile(",
            "重算更新数": "effective = sum",
        }
        for label, pattern in targets.items():
            a = self.section.find("a", string=label)
            line = self.data["files"][a["data-file"]].splitlines()[
                int(a["data-line"]) - 1
            ]
            self.assertIn(pattern, line, label)
