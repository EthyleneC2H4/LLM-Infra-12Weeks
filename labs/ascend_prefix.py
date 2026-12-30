"""用两条合成请求测量共享前缀。只读本地 Qwen 权重，默认不联网。"""

import argparse
import json
import statistics
from pathlib import Path
from time import perf_counter

from qwen_practice.weights import DEFAULT_MODEL, require_model


def common_prefix(a, b, block):
    """必须从第零位连续相等。保留最后一个输入位置以便得到下一词分数。"""
    if not a or not b or block < 1:
        raise ValueError("需要非空的两条输入和正块长")
    count = 0
    for left, right in zip(a, b):
        if left != right:
            break
        count += 1
    return count, (min(count, len(b) - 1) // block) * block


def requests(tok):
    context = "实验手册。第一页介绍网络请求，第二页介绍缓存，第三页是耗时表。\n" * 16

    def prompt(version, question):
        messages = [
            {
                "role": "system",
                "content": "版本 " + version + "。请依据手册回答。\n" + context,
            },
            {"role": "user", "content": question},
        ]
        return tok.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True
        )

    return (
        prompt("A", "哪页介绍缓存？"),
        prompt("A", "耗时表在第几页？"),
        prompt("B", "耗时表在第几页？"),
    )


def run(folder, device, repeats=5, block=16):
    import torch
    from qwen_practice.engine import load_base

    require_model(folder)
    if device == "npu":
        from ascend_device import select_npu

        select_npu(0)
    torch.set_num_threads(4)
    model, tokenizer = load_base(folder, device, full=True)
    a, b, changed = requests(tokenizer)
    common, reusable = common_prefix(a, b, block)
    changed_common, changed_blocks = common_prefix(a, changed, block)
    if not reusable:
        raise ValueError("没有完整公共块，请减小块长")
    first = torch.tensor([a[:reusable]], device=device)
    all_b = torch.tensor([b], device=device)
    tail = all_b[:, reusable:]

    def timed(inputs, past=None):
        if device == "npu":
            torch.npu.synchronize()
        start = perf_counter()
        result = model(inputs, past_key_values=past, use_cache=True, logits_to_keep=1)
        if device == "npu":
            torch.npu.synchronize()
        ms = 1000 * (perf_counter() - start)
        return ms, result.logits[0, -1].float().cpu()

    full, warm = [], []
    with torch.inference_mode():
        # 第 0 轮只预热。每轮独立建立前缀，避免 DynamicCache 被上一次续写污染。
        for i in range(repeats + 1):
            if i % 2 == 0:
                cold_ms, baseline = timed(all_b)
            cache = model(first, use_cache=True, logits_to_keep=1).past_key_values
            before = cache.get_seq_length()
            payload = sum(t.numel() * t.element_size() for pair in cache for t in pair)
            tail_ms, candidate = timed(tail, cache)
            if i % 2:
                cold_ms, baseline = timed(all_b)
            if before != reusable or cache.get_seq_length() != len(b):
                raise RuntimeError("缓存长度未对齐，先检查传入的后缀")
            error = (baseline - candidate).abs().max().item()
            if baseline.argmax() != candidate.argmax() or not error <= 1e-3:
                raise RuntimeError(
                    f"下一词分数未对齐，最大绝对误差 {error}。暂停耗时比较。"
                )
            if i:
                full.append(round(cold_ms, 4))
                warm.append(round(tail_ms, 4))
    return {
        "model": "Qwen2.5-0.5B-Instruct",
        "device": device,
        "dtype": str(model.dtype),
        "torch": str(torch.__version__),
        "threads": torch.get_num_threads(),
        "requests": "synthetic handbook A/B",
        "block": block,
        "prompt_tokens": len(b),
        "matched": common,
        "reused": reusable,
        "changed_matched": changed_common,
        "changed_reusable": changed_blocks,
        "kv_bytes": payload,
        "same_top1": True,
        "max_abs_last_round": error,
        "full_ms": full,
        "suffix_ms": warm,
        "full_median_ms": statistics.median(full),
        "suffix_median_ms": statistics.median(warm),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--device", choices=("cpu", "npu"), default="cpu")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--block", type=int, default=16)
    args = parser.parse_args()
    if args.repeats < 1 or args.block < 1:
        parser.error("重复次数和块长须为正整数")
    result = run(args.model, args.device, args.repeats, args.block)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
