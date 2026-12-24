"""W09–11 · 复用 KV、模拟权重量化、可手算的调度器。"""

import copy
import math
from statistics import mean

import torch
from tiny import (
    HEADS,
    LAYERS,
    WIDTH,
    corpus,
    decode,
    encode,
    evaluate,
    init,
    nbytes,
    rows,
    stream,
)
from torch import nn
from training import base


def prompt_ids(length, number=4082):
    """长提示只用于压力测试，训练集的正常输入长度是 6。"""
    filler = ("0123456789" * 13)[: length - 6]
    return torch.tensor([encode(filler + f"^{number:04d}=")])


@torch.inference_mode()
def w09(prompt=6, new=5):
    init()
    model, seed, steps = base()
    ids = prompt_ids(prompt)
    traces = []
    for cached in (False, True):
        lens, tokens, logits, footprint = [], [], [], []
        for token, last, n, state in stream(model, ids, new, cached):
            tokens.append(int(token.item()))
            lens.append(n)
            logits.append(last)
            footprint.append(sum(nbytes(t) for pair in state for t in pair))
        traces.append((lens, tokens, torch.stack(logits), footprint))
    plain, hot = traces
    torch.testing.assert_close(plain[2], hot[2], rtol=1e-4, atol=1e-5)
    assert plain[1] == hot[1]
    per_token = 2 * LAYERS * HEADS * (WIDTH // HEADS) * next(model.parameters()).element_size()
    assert hot[3][-1] == per_token * (prompt + new - 1)
    return {
        "seed": seed,
        "base_steps": steps,
        "prompt_tokens": prompt,
        "generated": decode(hot[1]),
        "full_lengths": plain[0],
        "cache_lengths": hot[0],
        "logit_max_abs": (plain[2] - hot[2]).abs().max().item(),
        "same_tokens": True,
        "kv_bytes_per_token": per_token,
        "kv_bytes_after_each_forward": hot[3],
    }


def fake_quant(weight, bits, rowwise):
    # 对称整数，保留零点，舍弃最负的额外编码。仅模拟，计算时反量化回 FP32。
    qmax = 2 ** (bits - 1) - 1
    maximum = weight.abs().amax(dim=1, keepdim=True) if rowwise else weight.abs().amax()
    scale = maximum.clamp_min(1e-12) / qmax
    codes = (weight / scale).round().clamp(-qmax, qmax).to(torch.int8)
    return codes.float() * scale, math.ceil(weight.numel() * bits / 8) + nbytes(scale)


@torch.no_grad()
def w10(bits=8):
    init()
    model, seed, steps = base()
    valid = rows(corpus(seed)[1])
    ref_logits = model(valid[:, :-1])[0]
    reports = {}
    for rowwise in (False, True):
        qmodel = copy.deepcopy(model)
        original, packed, max_weight_error = 0, 0, 0.0
        for layer in qmodel.modules():
            if isinstance(layer, nn.Linear):
                w = layer.weight
                q, payload = fake_quant(w, bits, rowwise)
                max_weight_error = max(max_weight_error, (w - q).abs().max().item())
                original += nbytes(w)
                packed += payload
                w.copy_(q)
        delta = qmodel(valid[:, :-1])[0] - ref_logits
        reports["per_row" if rowwise else "per_tensor"] = {
            "linear_fp32_bytes": original,
            "ideal_bytes_incl_scales": packed,
            "max_weight_abs": max_weight_error,
            "logits_rmse": delta.square().mean().sqrt().item(),
            "validation": evaluate(qmodel, valid),
        }
    return {
        "bits": bits,
        "seed": seed,
        "base_steps": steps,
        "reference": evaluate(model, valid),
        "mode": "fake quantization; FP32 compute; ideal packed size only",
        "comparisons": reports,
    }


def schedule(lengths, slots, continuous):
    """所有请求在 tick 0 到达。每个活跃请求每 tick 出一个 token，忽略 prefill。"""
    if not lengths or slots < 1 or min(lengths) < 1:
        raise ValueError("需要正数槽位与正数输出长度")
    left = lengths.copy()
    waiting, active = list(range(len(left))), []
    first, finish, trace = {}, {}, []
    while waiting or active:
        if continuous or not active:
            while waiting and len(active) < slots:
                active.append(waiting.pop(0))
        trace.append("".join(chr(65 + i) for i in active))
        t = len(trace)
        for i in active.copy():
            first.setdefault(i, t)
            left[i] -= 1
            if left[i] == 0:
                finish[i] = t
                active.remove(i)
    assert sum(map(len, trace)) == sum(lengths)
    return {
        "ticks": len(trace),
        "trace": trace,
        "first_ticks": [first[i] for i in range(len(lengths))],
        "end_ticks": [finish[i] for i in range(len(lengths))],
        "mean_first_tick": round(mean(first.values()), 2),
        "slot_utilization": round(sum(lengths) / (len(trace) * slots), 5),
    }


def w11(slots=2, block=4, lengths=None):
    if lengths is None:
        lengths = [8, 1, 2, 6, 1, 2]
    fixed = schedule(lengths, slots, False)
    rolling = schedule(lengths, slots, True)
    # 单独的页表算例，两个 14-token 提示共享开头的 10 个 token。
    prompt_len, common = 14, 10
    blocks = math.ceil(prompt_len / block)
    shared = common // block
    return {
        "units": "abstract ticks, not milliseconds",
        "output_lengths": lengths,
        "slots": slots,
        "static": fixed,
        "continuous": rolling,
        "pages": {
            "block": block,
            "prompt_tokens": prompt_len,
            "common_tokens": common,
            "separate_blocks": 2 * blocks,
            "shareable_full_blocks": shared,
            "shared_blocks_total": 2 * blocks - shared,
            "unused_tail_slots": 2 * (blocks * block - prompt_len),
        },
    }
