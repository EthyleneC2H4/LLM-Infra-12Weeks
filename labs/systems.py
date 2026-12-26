"""W05–08 · 张量账本、分块 attention、两个进程同步、单机分片数学。"""

import json
import math
import tempfile
from datetime import timedelta
from pathlib import Path
from statistics import median
from time import perf_counter

import torch
import torch.distributed as dist
from tiny import TinyLM, init, loss, nbytes, rows, targets
from torch.nn import functional as F
from training import train_step


def w05(tile=128):
    init()
    model = TinyLM()
    opt = torch.optim.AdamW(model.parameters())
    train_step(model, opt, rows(range(8)))
    weights = sum(nbytes(p) for p in model.parameters())
    grads = sum(nbytes(p.grad) for p in model.parameters() if p.grad is not None)
    states = sum(
        nbytes(t) for s in opt.state.values() for t in s.values() if torch.is_tensor(t)
    )
    # CUDA/Triton 的尾块思想，完全在 CPU 上做索引验证。
    n = 1003
    x, y = torch.randn(n), torch.randn(n)
    z = torch.full_like(x, torch.nan)
    grid = math.ceil(n / tile)
    for block in range(grid):
        idx = torch.arange(tile) + block * tile
        idx = idx[idx < n]
        z[idx] = x[idx] + y[idx]
    assert torch.equal(z, x + y)
    # 理想化 A[M,K] @ B[K,N]，输入各读一次、结果写一次。
    examples = []
    for m in (1, 128):
        k = nout = 512
        a, b = torch.randn(m, k), torch.randn(k, nout)
        ops = 2 * m * k * nout
        byte_floor = (m * k + k * nout + m * nout) * a.element_size()
        for _ in range(5):
            a @ b
        times = []
        for _ in range(21):
            start = perf_counter()
            a @ b
            times.append(1e6 * (perf_counter() - start))
        examples.append(
            {
                "m": m,
                "k": k,
                "n": nout,
                "flops": ops,
                "ideal_bytes": byte_floor,
                "ideal_flop_per_byte": round(ops / byte_floor, 3),
                "cpu_us_median": round(median(times), 2),
            }
        )
    return {
        "params": sum(p.numel() for p in model.parameters()),
        "fp32_bytes": weights,
        "grad_bytes": grads,
        "adamw_tensor_bytes": states,
        "parameter_grad_state_bytes": weights + grads + states,
        "simulated_vector_add": {
            "length": n,
            "tile": tile,
            "grid": grid,
            "invalid_lanes": grid * tile - n,
            "matched": True,
        },
        "matmul": examples,
    }


def tiled_attention(q, k, v, tile):
    """只沿 key 轴分块。用运行最大值 m、分母 z、加权和 u 合并各块。"""
    n, d = q.shape
    m = torch.full((n, 1), -torch.inf, dtype=q.dtype)
    z, u = torch.zeros_like(m), torch.zeros_like(q)
    for i in range(0, n, tile):
        sub_k, sub_v = k[i : i + tile], v[i : i + tile]
        s = q @ sub_k.T / math.sqrt(d)
        blocked = torch.arange(i, i + len(sub_k))[None, :] > torch.arange(n)[:, None]
        s.masked_fill_(blocked, -torch.inf)
        new_m = torch.maximum(m, s.amax(-1, keepdim=True))
        correction = (m - new_m).exp()
        p = (s - new_m).exp()
        u = u * correction + p @ sub_v
        z = z * correction + p.sum(-1, keepdim=True)
        m = new_m
    return u / z


def w06(tile=16, profile=False):
    init()
    n, d = 127, 32
    q, k, v = torch.randn(3, n, d).unbind()
    scores = q @ k.T / math.sqrt(d)
    scores.masked_fill_(torch.ones(n, n, dtype=torch.bool).triu(1), -torch.inf)
    ref = scores.softmax(dim=-1) @ v
    got = tiled_attention(q, k, v, tile)
    torch.testing.assert_close(got, ref, rtol=1e-4, atol=1e-5)
    out = {
        "seq": n,
        "dim": d,
        "tile": tile,
        "full_score_elements": n * n,
        "largest_score_tile_elements": n * min(n, tile),
        "max_abs": (ref - got).abs().max().item(),
    }
    if profile:
        from torch.profiler import ProfilerActivity
        from torch.profiler import profile as profiler

        with profiler(activities=[ProfilerActivity.CPU], record_shapes=True) as prof:
            tiled_attention(q, k, v, tile)
        events = sorted(prof.key_averages(), key=lambda e: e.self_cpu_time_total, reverse=True)
        out["cpu_profile"] = [
            {"op": e.key, "calls": e.count, "self_us": round(e.self_cpu_time_total, 2)}
            for e in events[:5]
        ]
    return out


def _ddp_worker(rank, directory, split):
    init(1)
    path = Path(directory)
    dist.init_process_group(
        "gloo",
        rank=rank,
        world_size=2,
        init_method=(path / "init").as_uri(),
        timeout=timedelta(seconds=45),
    )
    try:
        ddp = torch.nn.parallel.DistributedDataParallel(TinyLM())
        data = rows([1234, 5762, 9912, 8367, 3542, 2201, 8123, 7108])
        local = data[:split] if rank == 0 else data[split:]

        def backward(net, batch, weight=1.0):
            net.zero_grad(set_to_none=True)
            x, y = targets(batch)
            ce = loss(net(x)[0], y)
            (ce * weight).backward()
            gradients = torch.cat([p.grad.reshape(-1) for p in net.parameters()])
            return ce.item(), gradients

        # 对照模型没有 DDP hook，计算所有样本一次求均值的参考梯度。
        ref = TinyLM()
        ref.load_state_dict(ddp.module.state_dict())
        local_ce, raw = backward(ref, local)
        _, gold = backward(ref, data)
        _, naive = backward(ddp, local)
        # 两个 rank 有相同序列长度，按各自有监督 token 比例修正。
        _, scaled = backward(ddp, local, 2 * len(local) / len(data))
        torch.testing.assert_close(scaled, gold, rtol=1e-4, atol=2e-6)
        info = {
            "rank": rank,
            "n": len(local),
            "local_ce": round(local_ce, 5),
            "local_grad_norm": round(raw.norm().item(), 5),
            "ddp_grad_norm": round(naive.norm().item(), 5),
            "naive_max_abs": (naive - gold).abs().max().item(),
            "weighted_max_abs": (scaled - gold).abs().max().item(),
        }
        (path / f"{rank}.json").write_text(json.dumps(info))
    finally:
        dist.destroy_process_group()


def w07(uneven=False, rank0=None):
    if rank0 is not None and (uneven or not 1 <= rank0 <= 7):
        raise ValueError("rank0 必须在 1 到 7 之间，并且不能同时指定 uneven")
    split = rank0 if rank0 is not None else (2 if uneven else 4)
    if not (dist.is_available() and dist.is_gloo_available()):
        raise RuntimeError("本实验需要带 Gloo 后端的 PyTorch。请参考 labs/README.md。")
    with tempfile.TemporaryDirectory() as directory:
        torch.multiprocessing.spawn(
            _ddp_worker, args=(str(Path(directory).resolve()), split), nprocs=2, join=True
        )
        reports = [
            json.loads((Path(directory) / f"{rank}.json").read_text()) for rank in range(2)
        ]
    assert reports[0]["ddp_grad_norm"] == reports[1]["ddp_grad_norm"]
    return {"backend": "gloo", "world_size": 2, "uneven": split != 4, "ranks": reports}


def w08(parts=2):
    init()
    x, w1, w2 = torch.randn(16, 8), torch.randn(8, 16), torch.randn(16, 8)
    ref = F.gelu(x @ w1) @ w2
    # 权重用 [in, out] 约定。第一层切列，第二层切行。
    pairs = zip(w1.chunk(parts, dim=1), w2.chunk(parts, dim=0))
    partials = [F.gelu(x @ a) @ b for a, b in pairs]
    rebuilt = torch.stack(partials).sum(0)
    torch.testing.assert_close(ref, rebuilt, rtol=1e-4, atol=1e-5)
    # 4 位专家的 top-1 路由。这里只统计任务数，未发起 all-to-all。
    routes = {}
    for name, idx in {"uniform": list(range(4)) * 4, "skew": [0] * 13 + [1, 2, 3]}.items():
        counts = torch.bincount(torch.tensor(idx), minlength=4)
        routes[name] = {
            "counts": counts.tolist(),
            "max_over_mean": (counts.max() / counts.float().mean()).item(),
        }
    return {
        "simulation": "single CPU, no communication",
        "parts": parts,
        "partial_shape": list(partials[0].shape),
        "max_abs": (ref - rebuilt).abs().max().item(),
        "first_partial_only_max_abs": (ref - partials[0]).abs().max().item(),
        "routes": routes,
    }
