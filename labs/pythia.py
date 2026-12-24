"""真实模型选修 · 对照 Pythia-14M 的两次公开快照。仅 --fetch 时联网。"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
REPO = "EleutherAI/pythia-14m"
VERSIONS = {
    "step0": (
        "56079904bb80b7f36d3b794089f146e7a4d6efae",
        "495e509ae82ddbe9cf39558a13b10973822c7bcedd0c6fd7d3225620b9e2edb5",
    ),
    "step143000": (
        "f1545025bb394553a7f4e547db0874886f05ef9c",
        "116a02532db461f91386a5b20f942ff2c8d4de7341e21b55caafc3d7b25f49a1",
    ),
}
COMMON = {
    "config.json": "f97f966a66c444890ed461fff2a51eefb15d74303df05b948124719f199b0b17",
    "tokenizer.json": "870f4e2baa6b683221fa52004d5d6f40ab8c9d31961617304b78c910c2c3caf2",
}
TEXT = (
    "When the rain stopped, a student opened the window and looked at the empty street. "
    "A small brown bird landed on the bicycle and shook the water from its wings. "
    "The student put a notebook on the desk and began to draw the bird."
)


def get_files(root, fetch):
    for name, (commit, digest) in VERSIONS.items():
        for f, expected in {**COMMON, "model.safetensors": digest}.items():
            p = root / name / f
            if p.exists():
                if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                    raise SystemExit(f"{p} 内容与固定版本不符。请换一个新的 --model-dir。")
                continue
            if not fetch:
                raise SystemExit(
                    "本地未缓存。运行 python3 labs/pythia.py --fetch 获取两个官方快照，合计约 58 MiB。"
                )
            import requests

            url = f"https://huggingface.co/{REPO}/resolve/{commit}/{f}"
            print(f"取回官方文件 {name}/{f}")
            r = requests.get(url, timeout=(15, 90))
            r.raise_for_status()
            if hashlib.sha256(r.content).hexdigest() != expected:
                raise RuntimeError(f"{name}/{f} 与指定版本不同，已停止")
            p.parent.mkdir(exist_ok=True, parents=True)
            temp = p.with_suffix(p.suffix + ".tmp")
            temp.write_bytes(r.content)
            temp.replace(p)


@torch.inference_mode()
def measure(model, ids, tokenizer):
    full = model(ids, use_cache=False, output_hidden_states=True)
    logits = full.logits
    ce = torch.nn.functional.cross_entropy(logits[0, :-1], ids[0, 1:]).item()
    # 给相同前缀，比较只送最后一个 token 与完整前向的下一词分布。
    prefix = model(ids[:, :-1], use_cache=True)
    cache = prefix.past_key_values
    n = cache.get_seq_length()
    inc = model(ids[:, -1:], past_key_values=cache, use_cache=True, output_hidden_states=True)
    direct = logits[:, -1, :]
    diff = (inc.logits[:, -1, :] - direct).abs().max().item()
    assert n == ids.shape[1] - 1 and inc.past_key_values.get_seq_length() == ids.shape[1]
    deltas = [
        (a[:, -1] - b[:, -1]).abs().max().item()
        for a, b in zip(full.hidden_states, inc.hidden_states)
    ]
    # 保留两种精度下相同的误差判据，观察何时不满足。
    close = torch.allclose(inc.logits[:, -1, :], direct, atol=2e-4, rtol=1e-4)
    same = bool(inc.logits[:, -1, :].argmax(-1).eq(direct.argmax(-1)).all())
    scores, top = direct.softmax(dim=-1)[0].topk(3)
    return {
        "parameters": sum(p.numel() for p in model.parameters()),
        "mean_ce_nats": round(ce, 6),
        "perplexity": round(math.exp(ce), 3),
        "cache_before": n,
        "cache_after": inc.past_key_values.get_seq_length(),
        "cache_logit_max_abs": diff,
        "same_top1": same,
        "close_at_original_tolerance": close,
        "max_abs_by_hidden_state": deltas,
        "next_candidates": [
            [tokenizer.decode([k]), round(v, 6)] for k, v in zip(top.tolist(), scores.tolist())
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="仅缺文件时联网下载固定版本")
    parser.add_argument("--model-dir", type=Path, default=ROOT / ".models" / "pythia-14m")
    parser.add_argument(
        "--text", default=TEXT, help="在本地打分的英文文本，长度 2–256 个 token"
    )
    args = parser.parse_args()
    os.environ["USE_TF"] = "0"
    os.environ["USE_FLAX"] = "0"
    from tokenizers import Tokenizer
    from transformers import GPTNeoXForCausalLM
    from transformers import __version__ as hf_version

    get_files(args.model_dir, args.fetch)
    tok = Tokenizer.from_file(str(args.model_dir / "step143000" / "tokenizer.json"))
    tokens = tok.encode(args.text, add_special_tokens=False).ids
    if not 2 <= len(tokens) <= 256:
        parser.error("请改用 2 到 256 个 token 的文本。")
    ids = torch.tensor([tokens])
    torch.set_num_threads(1)
    info = {
        "model": REPO,
        "text": args.text,
        "tokens": len(tokens),
        "targets": len(tokens) - 1,
        "device": "cpu",
        "torch": str(torch.__version__),
        "transformers": hf_version,
        "atol": 0.0002,
        "rtol": 0.0001,
        "versions": {},
    }
    for name, (commit, _) in VERSIONS.items():
        model = GPTNeoXForCausalLM.from_pretrained(
            args.model_dir / name,
            local_files_only=True,
            use_safetensors=True,
            dtype=torch.float32,
            attn_implementation="eager",
        ).eval()
        info["versions"][name] = {
            "revision": commit,
            "fp32": measure(model, ids, tok),
            "float64_model": measure(model.double(), ids, tok),
        }
    out = ROOT / "results" / "pythia.json"
    out.parent.mkdir(exist_ok=True, parents=True)
    text = json.dumps(info, ensure_ascii=False, allow_nan=False, indent=2)
    out.write_text(text + "\n")
    print(text)
    print("已写入 results/pythia.json")


if __name__ == "__main__":
    main()
