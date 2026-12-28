"""Qwen 专题的回归测试。只写临时目录，绝不下载或读取学生的模型。"""

import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs"
sys.path.insert(0, str(LABS))


def require_module(name):
    if not (LABS / "qwen_practice" / (name + ".py")).exists():
        raise AssertionError(f"缺少 {name} 对应的可执行练习")


class TicketPractice(unittest.TestCase):
    def test_exploration_loads_a_sibling_sft_but_never_overwrites_it(self):
        import qwen_lab
        from qwen_practice.task import fingerprint

        self.assertTrue(
            hasattr(qwen_lab, "source_run"), "需要能从一份已完成的 SFT 分出温度实验"
        )
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder) / "longer/sft"
            (parent / "adapter").mkdir(parents=True)
            (parent / "adapter/adapter_model.safetensors").touch()
            (parent / "report.json").write_text(
                json.dumps({"task": fingerprint("dev"), "stage": "sft"})
            )
            args = qwen_lab.options().parse_args(
                [
                    "rl",
                    "--run",
                    "warm",
                    "--from-run",
                    "longer",
                    "--temperature",
                    "1.6",
                    "--output",
                    folder,
                ]
            )
            qwen_lab.validate(args)
            qwen_lab.preflight(args, Path(folder) / "warm")
            self.assertEqual(qwen_lab.source_run(args), parent.parent)
            args.temperature = 0
            self.assertRaisesRegex(ValueError, "temperature", qwen_lab.validate, args)
            args.temperature = 1.6
            args.from_run = "../wrong"
            self.assertRaisesRegex(ValueError, "run", qwen_lab.validate, args)

    def test_stage_preflight_prevents_writing_over_results_and_stale_tests(self):
        from qwen_lab import options, run

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "first/sft").mkdir(parents=True)
            existing = root / "first/sft/report.json"
            existing.write_text('{"task":"old","stage":"sft"}')
            args = ["--output", tmp, "--model", tmp]
            with self.assertRaisesRegex(ValueError, "已存在"):
                run(options().parse_args(["sft", *args]))
            with self.assertRaisesRegex(ValueError, "SFT"):
                run(options().parse_args(["rl", *args]))
            self.assertEqual(existing.read_text(), '{"task":"old","stage":"sft"}')

    def test_serve_binds_to_loopback_and_rejects_invalid_input(self):
        require_module("service")
        from threading import Thread
        from urllib.error import HTTPError

        from qwen_practice.service import request, server

        with server(0, "base", lambda t: {"free": t, "route": "A0"}) as http:
            self.assertEqual(http.server_address[0], "127.0.0.1")
            worker = Thread(target=http.serve_forever, daemon=True)
            worker.start()
            try:
                port = http.server_port
                self.assertEqual(request(port, "发票")["stage"], "base")
                self.assertEqual(request(port, "账号")["free"], "账号")
                for invalid in ["", "a" * 513]:
                    with self.assertRaises(HTTPError) as error:
                        request(port, invalid)
                    self.assertEqual(error.exception.code, 400)
            finally:
                http.shutdown()
                worker.join(4)

    def test_compare_refuses_cross_split_or_changed_questions(self):
        require_module("reports")
        from qwen_practice.reports import compare

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = {
                "stage": "base",
                "split": "dev",
                "task": "a",
                "metrics": {
                    "n": 16,
                    "free_exact": 3,
                    "route_exact": 4,
                    "format_ok": 7,
                    "reward": 0.375,
                },
            }
            other = {**base, "stage": "rl", "metrics": {**base["metrics"], "route_exact": 6}}
            for obj in [base, other]:
                (root / obj["stage"]).mkdir()
                (root / obj["stage"] / "report.json").write_text(json.dumps(obj))
            self.assertEqual(compare(root, ["base", "rl"], "dev")[1]["route_exact"], 6)
            for key, value in [("task", "b"), ("split", "test"), ("stage", "dpo")]:
                (root / "rl" / "report.json").write_text(json.dumps({**other, key: value}))
                with self.assertRaises(ValueError):
                    compare(root, ["base", "rl"], "dev")

    def test_unseen_text_and_balanced_actions(self):
        require_module("task")
        from qwen_practice.task import tickets

        seen = set()
        for split, repeats in [("train", 4), ("dev", 2), ("test", 2)]:
            rows = tickets(split)
            fresh = {row.text for row in rows}
            self.assertEqual(len(fresh), 8 * repeats)
            self.assertFalse(fresh & seen)
            seen.update(fresh)
            self.assertEqual(
                Counter(r.code for r in rows), {c + d: repeats for c in "ABCD" for d in "01"}
            )
        self.assertRaises(ValueError, tickets, "other")

    def test_reward_cannot_be_earned_with_extra_text(self):
        require_module("task")
        from qwen_practice.task import advantages, reward

        for guess, expected in [
            ("B1", 1),
            ("B0", 0.5),
            ("A1", 0.5),
            ("A0", 0),
            (" B1", 0),
            ("B1。", 0),
            ("B", 0),
            ("B2", 0),
            ("B1\n", 0),
        ]:
            self.assertEqual(reward(guess, "B1"), expected)
        self.assertEqual(advantages([0.5, 0.5, 0.5, 0.5]), [0, 0, 0, 0])
        self.assertEqual(advantages([1, 0.5, 0]), [0.75, 0, -0.75])
        self.assertRaises(ValueError, advantages, [1])

    def test_check_works_without_optional_packages_and_bad_inputs_do_not_download(self):
        cli = LABS / "qwen_lab.py"
        self.assertTrue(cli.is_file(), "找不到 Qwen 练习入口")
        with tempfile.TemporaryDirectory() as temp:

            def invoke(*args):
                return subprocess.run(
                    [sys.executable, "-S", str(cli), *args],
                    cwd=temp,
                    text=True,
                    check=False,
                    capture_output=True,
                    timeout=10,
                )

            check = invoke("check", "--model", temp)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertEqual(
                json.loads(check.stdout)["samples"], {"train": 32, "dev": 16, "test": 16}
            )
            for args, hint in [
                (("infer", "--model", temp), "fetch"),
                (("rl", "--group", "1", "--model", temp), "group"),
                (("lm", "--run", "../data", "--model", temp), "run"),
                (("sft", "--steps", "0", "--model", temp), "steps"),
            ]:
                fail = invoke(*args)
                self.assertNotEqual(fail.returncode, 0)
                self.assertIn(hint, fail.stderr)
                self.assertNotIn("Traceback", fail.stderr)
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_download_never_replaces_an_existing_different_file(self):
        require_module("weights")
        from qwen_practice.weights import fetch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            existing = root / "model.safetensors"
            existing.write_bytes(b"student data")
            with self.assertRaisesRegex(ValueError, "model.safetensors"):
                fetch(root, "modelscope")
            self.assertEqual(existing.read_bytes(), b"student data")
            self.assertEqual(list(root.iterdir()), [existing])

    def test_free_text_and_constrained_accuracy_are_counted_separately(self):
        require_module("task")
        from qwen_practice.task import summarize

        rows = [
            {"target": "A0", "free": "A0", "route": "A1"},
            {"target": "B1", "free": "答案为 B1", "route": "B1"},
            {"target": "B0", "free": "C0", "route": "B0"},
            {"target": "C1", "free": "C1\n", "route": "A0"},
        ]
        result = summarize(rows)
        self.assertEqual(
            (result["n"], result["format_ok"], result["free_exact"], result["route_exact"]),
            (4, 2, 1, 2),
        )
        self.assertEqual((result["category_ok"], result["priority_ok"]), (3, 2))
        self.assertAlmostEqual(result["reward"], 0.625)
        self.assertRaises(ValueError, summarize, [])


@unittest.skipUnless(
    all(importlib.util.find_spec(k) for k in ["torch", "peft", "transformers"]), "选修模型环境"
)
class TrainingSemantics(unittest.TestCase):
    def test_logp_uses_the_same_temperature_for_both_sampled_tokens(self):
        import inspect

        from qwen_practice.engine import prompt_ids, sample_group

        self.assertIn("temperature", inspect.signature(sample_group).parameters)
        import torch

        net, tok = tiny_qwen()
        net.eval()
        guesses, scores = sample_group(net, tok, "取件", 4, temperature=1.6)
        letters = [tok.convert_tokens_to_ids(c) for c in "ABCD"]
        digits = [tok.convert_tokens_to_ids(c) for c in "01"]
        prompt = prompt_ids(tok, "取件")
        for code, score in zip(guesses, scores, strict=True):
            i = "ABCD".index(code[0])
            logits = net(torch.tensor([prompt + [letters[i]]])).logits[0, -2:]
            first = (logits[0, letters] / 1.6).log_softmax(-1)[i]
            second = (logits[1, digits] / 1.6).log_softmax(-1)[int(code[1])]
            torch.testing.assert_close(score, first + second)

    def test_incremental_decode_grows_the_cache_by_exactly_one_position(self):
        require_module("engine")
        from qwen_practice import engine

        self.assertTrue(hasattr(engine, "cache_probe"), "需要能核对一次增量前向的实验")
        net, tok = tiny_qwen()
        report = engine.cache_probe(net.eval(), tok, "取件")
        self.assertEqual(report["after"], report["before"] + 1)
        self.assertEqual(report["bytes_per_token"], 192)
        self.assertLess(report["max_abs_logit_delta"], 1e-4)
        self.assertTrue(report["same_top1"])

    def test_supervised_loss_only_counts_the_reply_and_eos(self):
        require_module("engine")
        from qwen_practice.engine import pack

        batch = pack([([1, 2, 3], [4, 5, 6]), ([2], [5, 6])], pad=0, device="cpu")
        self.assertEqual(
            batch["labels"].tolist(),
            [[-100, -100, -100, 4, 5, 6], [-100, 5, 6, -100, -100, -100]],
        )
        self.assertEqual(batch["attention_mask"][1].tolist(), [1, 1, 1, 0, 0, 0])
        self.assertEqual(batch["input_ids"][0].tolist(), [1, 2, 3, 4, 5, 6])

    def test_dpo_uses_the_frozen_reference_and_policy_gradient_has_the_right_sign(self):
        require_module("train")
        import torch
        from qwen_practice.train import dpo_loss, reinforce_loss

        chosen_and_other = torch.tensor([-2.0, -1.0], requires_grad=True)
        ref = torch.tensor([-2.0, -1.0])
        loss = dpo_loss(chosen_and_other, ref, 0.2)
        self.assertAlmostEqual(loss.item(), math.log(2), places=5)
        loss.backward()
        self.assertLess(chosen_and_other.grad[0], 0)
        self.assertGreater(chosen_and_other.grad[1], 0)
        logp = torch.tensor([-0.8, -0.4, -0.2], requires_grad=True)
        loss = reinforce_loss(logp, [1, 0.5, 0])
        loss.backward()
        self.assertEqual(logp.grad.tolist(), [-0.25, 0, 0.25])
        self.assertEqual(reinforce_loss(logp, [0, 0, 0]).item(), 0)

    def test_tiny_qwen_keeps_the_prompt_out_of_sft_and_samples_its_own_policy(self):
        require_module("engine")
        require_module("train")
        import torch
        from qwen_practice.engine import encode, predict, sample_group
        from qwen_practice.task import Ticket
        from qwen_practice.train import tune, update

        torch.set_num_threads(1)
        torch.manual_seed(12)
        net, tok = tiny_qwen()
        row = Ticket("取件", "B1")
        prompt, labels = encode(tok, row, "sft")
        self.assertEqual(labels, [tok.convert_tokens_to_ids(t) for t in ("B", "1", "<eos>")])
        self.assertGreater(len(prompt), 3)
        prefix, lm = encode(tok, row, "lm")
        self.assertEqual(prefix, [])
        self.assertEqual(lm[-1], tok.eos_token_id)
        self.assertGreater(len(lm), 3)
        net = tune(net)
        view = predict(net, tok, ["取件", "货到哪里了"])
        self.assertEqual(len(view), 2)
        self.assertRegex(view[0]["route"], "^[A-D][01]$")
        guesses, logp = sample_group(net, tok, "取件", 6)
        self.assertEqual(len(guesses), 6)
        self.assertTrue(logp.requires_grad)
        self.assertTrue(torch.isfinite(logp).all())
        self.assertEqual(tuple(logp.shape), (6,))
        for stage in ("lm", "sft", "dpo", "rl"):
            with self.subTest(stage=stage):
                old = {k: p.detach().clone() for k, p in net.named_parameters()}
                record = update(net, tok, stage, steps=4, lr=0.002, group=8, seed=8)
                self.assertGreater(record["updates"], 0)
                moved = [k for k, p in net.named_parameters() if not torch.equal(p, old[k])]
                self.assertTrue(moved)
                self.assertTrue(all("lora_" in k for k in moved))
                if stage == "dpo":
                    self.assertAlmostEqual(record["trace"][0]["loss"], math.log(2), places=5)
                if stage == "rl":
                    self.assertEqual(len(record["trace"][0]["scores"]), 8)

    def test_reload_keeps_the_sft_parent_unchanged(self):
        require_module("engine")
        require_module("train")
        import torch
        from qwen_practice.engine import predict
        from qwen_practice.train import tune, update

        torch.manual_seed(11)
        net, tok = tiny_qwen()
        with tempfile.TemporaryDirectory() as temp:
            from transformers import Qwen2ForCausalLM

            base = Path(temp) / "base"
            parent = Path(temp) / "sft"
            net.save_pretrained(base)
            net = tune(Qwen2ForCausalLM.from_pretrained(base))
            update(net, tok, "sft", steps=3, lr=0.001, group=4, seed=1)
            expected = predict(net, tok, ["账号"])
            net.save_pretrained(parent, safe_serialization=True)
            before = (parent / "adapter_model.safetensors").read_bytes()
            branch = tune(Qwen2ForCausalLM.from_pretrained(base), parent)
            self.assertEqual(predict(branch, tok, ["账号"]), expected)
            update(branch, tok, "rl", steps=2, lr=0.001, group=4, seed=1)
            self.assertEqual(before, (parent / "adapter_model.safetensors").read_bytes())


def tiny_qwen():
    """A random two-layer Qwen and a tiny local tokenizer. No hub access or pretrained files."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["USE_TF"] = "0"
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, Qwen2Config, Qwen2ForCausalLM

    words = ["<pad>", "<eos>", "<unk>", *list("ABCD01取件货账号物流退款发票普通紧急")]
    backend = Tokenizer(
        models.WordLevel({t: i for i, t in enumerate(words)}, unk_token="<unk>")
    )
    backend.pre_tokenizer = pre_tokenizers.Split("", behavior="isolated")
    backend.decoder = decoders.Fuse()
    tok = PreTrainedTokenizerFast(
        tokenizer_object=backend, pad_token="<pad>", eos_token="<eos>", unk_token="<unk>"
    )
    tok.chat_template = "{% for m in messages %}{{m['content']}}{{eos_token}}{% endfor %}"
    cfg = Qwen2Config(
        vocab_size=len(tok),
        hidden_size=24,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=2,
        intermediate_size=36,
        max_position_embeddings=256,
        pad_token_id=0,
        bos_token_id=1,
        eos_token_id=1,
        tie_word_embeddings=True,
    )
    return Qwen2ForCausalLM(cfg), tok
