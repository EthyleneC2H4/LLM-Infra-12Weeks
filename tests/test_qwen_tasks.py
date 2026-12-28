"""用户练习创建和答题检查只访问临时副本。"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class HandsOn(unittest.TestCase):
    def check_work(self, *args):
        return subprocess.run(
            [sys.executable, "-I", "-S", str(self.project / "labs/qwen_work.py"), *args],
            cwd=self.project.parent,
            text=True,
            capture_output=True,
            timeout=12,
            check=False,
        )

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "学习包 #1"
        self.assertTrue((ROOT / "labs/qwen_work.py").exists(), "缺少手写练习入口")
        shutil.copytree(
            ROOT / "labs", self.project / "labs", ignore=shutil.ignore_patterns("__pycache__")
        )
        self.copy = self.project / "results/qwen/my_tasks.py"

    def test_reference_has_four_passing_exercises_and_never_creates_a_student_answer(self):
        for no in "1234":
            result = self.check_work(no, "--reference")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("通过", result.stdout)
        self.assertFalse(self.copy.exists())

    def test_second_initialization_preserves_work_and_feedback_detects_bad_masks(self):
        init = self.check_work("init")
        self.assertEqual(init.returncode, 0, init.stderr)
        self.assertTrue(self.copy.exists())
        self.assertNotEqual(self.check_work("3").returncode, 0)
        self.copy.write_text(
            "def labels(prefix,reply,padding):\n    return prefix+reply\n", encoding="utf-8"
        )
        first = self.copy.read_bytes()
        self.assertEqual(self.check_work("init").returncode, 0)
        self.assertEqual(self.copy.read_bytes(), first)
        failed = self.check_work("3")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("-100", failed.stdout + failed.stderr)
        self.copy.write_text(
            "def labels(prefix,reply,padding):\n    return [-100]*len(prefix)+reply+[-100]*padding\n",
            encoding="utf-8",
        )
        self.assertEqual(self.check_work("3").returncode, 0)
