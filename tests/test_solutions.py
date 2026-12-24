"""每道题先跑新边界，再由 labs/check.py 复用与学生相同的公开样例。"""

import math
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

import torch

from labs import check

ROOT = Path(__file__).resolve().parents[1]


class WeeklySolutions(unittest.TestCase):
    def module(self, week):
        file = ROOT / "solutions" / f"w{week:02}" / "solution.py"
        if not file.is_file():
            self.fail(f"W{week:02} 还不能从独立的参考文件运行")
        return runpy.run_path(str(file))

    def solution(self, week):
        return self.module(week)[f"w{week:02}"]

    def test_public_examples_against_every_reference(self):
        for week in range(1, 13):
            with self.subTest(week=week):
                check.test(week, self.solution(week))

    def test_shift_leaves_input_untouched_and_preserves_zero(self):
        shift = self.solution(1)
        ids = [0, 4, 0]
        x, y = shift(ids)
        self.assertEqual((x, y), ([0, 4], [4, 0]))
        x[0] = 7
        self.assertEqual(ids, [0, 4, 0])
        with self.assertRaises(ValueError):
            shift([4])

    def test_update_clears_a_stale_gradient_and_reports_loss_before_step(self):
        update = self.solution(2)
        net = torch.nn.Linear(1, 2, bias=False)
        torch.nn.init.zeros_(net.weight)
        net.weight.grad = torch.full_like(net.weight, 10.0)
        opt = torch.optim.SGD(net.parameters(), lr=0.5)
        ce = update(net, opt, torch.tensor([[2.0]]), torch.tensor([0]))
        self.assertAlmostEqual(ce, math.log(2), places=6)
        torch.testing.assert_close(net.weight, torch.tensor([[0.5], [-0.5]]))

    def test_dedup_before_cut_preserves_first_appearance(self):
        split = self.solution(3)
        self.assertEqual(split(["Z", "Z", "A", "Q", "Z", "A"], 2), (["Z", "A"], ["Q"]))
        self.assertEqual(split([], 0), ([], []))
        with self.assertRaises(ValueError):
            split(["a", "b"], -1)

    def test_mask_keeps_the_first_answer_not_the_prompt(self):
        mask = self.solution(4)
        self.assertEqual(mask([9, 5, 0], 2), [-100, 0])
        self.assertEqual(mask([9, 5, 0], 3), [-100, -100])
        with self.assertRaises(ValueError):
            mask([9, 5], 0)

    def test_reverse_checker_keeps_leading_zero_and_requires_terminator(self):
        correct = self.module(4)["correct_reverse"]
        self.assertTrue(correct("^4082=", "2804;"))
        self.assertTrue(correct("^0017=", "7100;"))
        for bad in ["4082;", "2804", " 2804;", "2804;;", "2804;\n"]:
            self.assertFalse(correct("^4082=", bad))
        self.assertFalse(correct("^82=", "28;"))

    def test_matmul_writes_the_output_once(self):
        cost = self.solution(5)
        self.assertEqual(cost(8, 16, 32, 2), (8192, 1792))
        self.assertEqual(cost(1, 16, 32, 2), (1024, 1120))

    def test_softmax_does_not_normalize_across_examples(self):
        softmax = self.solution(6)
        x = torch.tensor([[-1e4, -1e4], [0.0, math.log(3)]], dtype=torch.float64)
        expected = torch.tensor([[0.5, 0.5], [0.25, 0.75]], dtype=torch.float64)
        torch.testing.assert_close(softmax(x), expected)
        torch.testing.assert_close(softmax(x + 80000), expected)
        torch.testing.assert_close(
            softmax(torch.tensor([[0.0, -torch.inf]])), torch.tensor([[1.0, 0.0]])
        )

    def test_empty_rank_cannot_poison_the_global_loss(self):
        combine = self.solution(7)
        self.assertEqual(combine([math.nan, 2.0, 6.0], [0, 3, 9]), 5.0)
        for means, counts in [([2], [1, 2]), ([1, 2], [-1, 2]), ([], [])]:
            with self.assertRaises(ValueError):
                combine(means, counts)

    def test_feed_forward_keeps_gradient_and_rejects_uneven_partition(self):
        f = self.solution(8)
        x = torch.tensor([[1.0, 2.0]], requires_grad=True)
        a = torch.tensor([[1.0, 0.0, -1.0, 0.0], [0.0, 1.0, 0.0, -1.0]])
        b = torch.tensor([[1.0], [2.0], [-1.0], [-2.0]])
        # GELU(z) - GELU(-z) = z。这里的完整映射为 x0 + 2*x1。
        out = f(x, a, b, 2)
        torch.testing.assert_close(out, torch.tensor([[5.0]]))
        out.sum().backward()
        torch.testing.assert_close(x.grad, torch.tensor([[1.0, 2.0]]))
        for parts in [0, 3, 8]:
            with self.assertRaises(ValueError):
                f(x, a, b, parts)

    def test_kv_adds_actual_lengths(self):
        kv = self.solution(9)
        self.assertEqual(kv(24, 2, 64, 2, [128, 512, 1024, 2048]), 45613056)
        self.assertEqual(kv(32, 8, 128, 2, [4096]), 536870912)
        with self.assertRaises(ValueError):
            kv(1, 1, 1, 2, [-1])

    def test_quantization_rounds_once_per_matrix(self):
        size = self.solution(10)
        self.assertEqual(size(2, 3, 4), 11)
        self.assertEqual(size(1, 5, 4), 7)
        self.assertEqual(size(1, 2**54 + 1, 4), 2**53 + 5)

    def test_partial_prefix_block_is_private(self):
        paged = self.solution(11)
        self.assertEqual([paged(9, 9, n, 4) for n in (3, 4, 7, 8, 9)], [6, 5, 5, 4, 4])
        self.assertEqual(paged(0, 0, 0, 4), 0)
        for args in [(3, 4, 4, 2), (3, 3, 0, 0)]:
            with self.assertRaises(ValueError):
                paged(*args)

    def test_first_real_token_can_be_zero_and_events_can_arrive_together(self):
        metrics = self.solution(12)
        events = iter([(20, None), (22, 0), (22, 5), (30, 9), (90, None)])
        self.assertEqual(metrics(20, events), (2, 4))
        self.assertEqual(metrics(4, [(4, 0)]), (0, None))
        for events in [[], [(8, None)], [(1, 3)], [(8, 7), (7, 5)]]:
            with self.assertRaises(ValueError):
                metrics(4, events)


class ReferenceCommand(unittest.TestCase):
    def test_all_references_are_runnable_without_changing_the_learners_work(self):
        starter = ROOT / "labs/my_lab.py"
        previous = starter.read_bytes()
        proc = subprocess.run(
            [sys.executable, str(ROOT / "labs/check.py"), "all", "--reference"],
            cwd=ROOT / "tests",
            capture_output=True,
            check=False,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("12/12", proc.stdout)
        self.assertEqual(starter.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
