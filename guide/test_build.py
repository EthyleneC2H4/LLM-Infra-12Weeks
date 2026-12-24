"""指南构建检查。只需安装 guide/requirements.txt，不会训练模型。"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class BookChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.page.select_one("#localdata").string)

    def test_all_routes_and_offline_previews_resolve_within_the_repo(self):
        slugs = {article["data-page"] for article in self.page.select("article[data-page]")}
        for link in self.page.select("a[href]"):
            target = link["href"]
            with self.subTest(target=target):
                if target == "#book":
                    self.assertIsNotNone(self.page.select_one("#book[tabindex]"))
                elif target.startswith("#"):
                    self.assertIn(target[1:].split("-")[0], slugs)
                elif not target.startswith("https://"):
                    path = (ROOT / target).resolve()
                    self.assertTrue(path.is_relative_to(ROOT))
                    self.assertTrue(path.is_file())
                if link.get("data-file"):
                    content = self.data["files"][target]
                    self.assertEqual(content, (ROOT / target).read_text(encoding="utf-8"))
        self.assertNotIn("labs/my_lab.py", self.data["files"])

    def test_every_week_has_an_unspoiled_prediction_and_a_runnable_reference(self):
        for n in range(1, 13):
            with self.subTest(week=n):
                week = f"w{n:02}"
                article = self.page.select_one(f'[data-page="{week}"]')
                quiz = article.select_one("[data-quiz]")
                self.assertIsNotNone(quiz, "周计划里找不到可操作的预测题")
                self.assertEqual(len(quiz.select("button[data-choice]")), 3)
                self.assertIsNotNone(article.select_one(f'a[href="#s{n:02}"]'))
                self.assertIsNone(article.select_one("pre .language-python"))
                answer = self.page.select_one(f'[data-page="s{n:02}"]')
                self.assertIsNotNone(answer)
                code = answer.select_one("details.reference .language-python")
                source = (ROOT / f"solutions/{week}/solution.py").read_text(encoding="utf-8")
                self.assertEqual(code.get_text().strip(), source.strip())
                self.assertIsNone(code.find_parent("details").get("open"))
                self.assertEqual(len(article.select("[data-check]")), 4)

    def test_playlist_links_match_the_schedule_and_note_keys_survive(self):
        articles = self.page.select("article[data-page^=w]")
        self.assertEqual(len(articles), 12)
        table = self.page.select('[data-page="videos"] tbody tr')
        self.assertEqual(len(table), 36)
        links = [tr.select_one("td:nth-child(2) a")["href"] for tr in table]
        self.assertEqual([a["href"] for a in self.page.select(".playlist a")], links)
        self.assertEqual(
            [t["data-note"] for t in self.page.select("textarea[data-note]")],
            [f"w{i:02}" for i in range(1, 13)],
        )

    def test_each_recording_has_a_task_that_leads_to_its_own_answer(self):
        rows = self.page.select('[data-page="videos"] tbody tr')
        self.assertEqual(len(rows), 36)
        for row in rows:
            lesson = row.select_one("td:first-child a")["href"]
            task = row.select_one("td:nth-child(5) a")
            self.assertIsNotNone(task, lesson)
            self.assertEqual(task["href"], "#s" + lesson[2:4])
            self.assertTrue(task.get_text(strip=True))

    def test_progress_surfaces_share_stable_week_and_video_keys(self):
        lecture_ids = [b["data-seen"] for b in self.page.select(".playlist [data-seen]")]
        video_ids = [b["data-seen"] for b in self.page.select(".vids [data-seen]")]
        self.assertEqual(len(set(lecture_ids)), 36)
        self.assertEqual(lecture_ids, video_ids)
        for n in range(1, 13):
            week = f"w{n:02}"
            page = self.page.select_one(f'[data-page="{week}"]')
            self.assertIsNotNone(page.select_one(f'[data-quick-note="{week}"]'))
            self.assertIsNotNone(
                self.page.select_one(f'[data-page="notebook"] [data-quick-note="{week}"]')
            )
            self.assertIsNotNone(self.page.select_one(f'[data-tile="{week}"]'))
            for step in "ABCD":
                self.assertIsNotNone(page.select_one(f'#{week}{step}[tabindex="-1"]'))

    def test_reader_has_labels_and_searchable_lecture_targets(self):
        dialogs = self.page.select("dialog")
        self.assertGreaterEqual(len(dialogs), 3)
        for item in dialogs:
            self.assertIsNotNone(self.page.find(id=item.get("aria-labelledby")))
        for slider in self.page.select('input[type="range"]'):
            self.assertTrue(
                slider.has_attr("aria-label")
                or self.page.find("label", attrs={"for": slider["id"]})
            )
        self.assertIsNotNone(self.page.select_one('a.skip[href="#book"]'))
        self.assertIsNotNone(self.page.select_one('[data-page="home"] [data-phase-filter]'))

    def test_lesson_video_metadata_carries_real_times_and_links(self):
        clips = self.data.get("clips", [])
        self.assertEqual(len(clips), 36)
        self.assertEqual(sum(c["seconds"] for c in clips), 106370)
        self.assertEqual(
            [v["href"] for v in clips], [a["href"] for a in self.page.select(".playlist a")]
        )
        self.assertTrue(all(c["lesson"] in ("A", "B") for c in clips))
        self.assertEqual(clips[0]["seconds"], 2061)
        self.assertEqual(clips[-1]["week"], "w12")

    def test_check_detects_a_changed_solution_without_leaking_student_work(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            for part in ["guide", "labs", "solutions", "weeks", "examples", "tests"]:
                shutil.copytree(
                    ROOT / part, repo / part, ignore=shutil.ignore_patterns("__pycache__")
                )
            for f in ROOT.glob("*.md"):
                shutil.copy(f, repo / f.name)
            shutil.copy(ROOT / "index.html", repo)
            cmd = [sys.executable, "guide/build.py"]
            first = subprocess.run(
                [*cmd, "--check"], cwd=repo, text=True, capture_output=True, check=False
            )
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            answer = repo / "solutions/w01/solution.py"
            change = uuid4().hex
            answer.write_text(answer.read_text() + f"\n# {change}\n")
            stale = subprocess.run(
                [*cmd, "--check"], cwd=repo, check=False, capture_output=True
            )
            self.assertNotEqual(stale.returncode, 0)
            personal = repo / "labs/my_lab.py"
            secret = uuid4().hex
            personal.write_text(personal.read_text() + f"\n# {secret}\n")
            subprocess.run(cmd, cwd=repo, check=True, capture_output=True)
            built = (repo / "index.html").read_text()
            self.assertIn(change, built)
            self.assertNotIn(secret, built)
            subprocess.run([*cmd, "--check"], cwd=repo, check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
