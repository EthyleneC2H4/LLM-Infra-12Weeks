"""同一份 FP32 小样本，先单进程，再用两个进程手工做一次梯度规约。"""

import argparse
import json
import os
from datetime import timedelta
from pathlib import Path

import torch
import torch.distributed as dist
from torch.nn import functional as F


def select_npu(local_rank):
    try:
        import torch_npu
    except (ImportError, OSError) as error:
        raise SystemExit(
            "当前环境不能加载 torch_npu。先核对驱动、CANN、PyTorch 和插件版本。"
        ) from error
    if not torch.npu.is_available() or local_rank >= torch.npu.device_count():
        raise SystemExit("该进程没有可见的昇腾设备。请核对可见卡数和 LOCAL_RANK。")
    torch.npu.set_device(local_rank)
    return torch_npu


def data():
    # 先在 CPU 固定输入、参数与标签，两个 rank 看到完全相同的原始数据。
    gen = torch.Generator().manual_seed(42)
    x = torch.randn(8, 4, generator=gen)
    w = torch.randn(4, 3, generator=gen) / 4
    labels = torch.tensor([0, 1, 2, 0, 1, 2, 1, 0])
    return x, w, labels


def step(batch, device, reduction="weighted"):
    x, initial, labels = batch
    x, labels = x.to(device), labels.to(device)
    weight = initial.to(device).detach().requires_grad_()
    logits = x @ weight
    loss = F.cross_entropy(logits, labels)
    loss.backward()
    grad = weight.grad.detach().clone()
    if reduction is not None and dist.is_initialized():
        # 本地 loss 已按样本求均值。先乘本地权重，再求和；不会再除一次进程数。
        share = len(x) / 8 if reduction == "weighted" else 1 / dist.get_world_size()
        grad.mul_(share)
        dist.all_reduce(grad, op=dist.ReduceOp.SUM)
    updated = weight.detach() - 0.1 * grad
    return {
        "logits": logits.detach(),
        "loss": loss.detach(),
        "grad": grad,
        "updated": updated,
    }


def compare(reference, actual):
    return {
        key: (value.cpu() - reference[key]).abs().max().item()
        for key, value in actual.items()
    }


def check(device, rank, world_size, split):
    x, weight, y = data()
    gold = step((x, weight, y), "cpu", None)
    if world_size == 1:
        cases = {}
        for label, batch in (
            ("same", (x, weight, y)),
            ("features", (x.flip(1), weight, y)),
            ("labels", (x, weight, y.roll(1))),
        ):
            cases[label] = compare(gold, step(batch, device))
        return cases

    local = slice(None, split) if rank == 0 else slice(split, None)
    cases = {}
    for name in ("equal", "weighted"):
        local_step = step((x[local], weight, y[local]), device, name)
        # 本地输出、损失可以不同，只与全批基准比同步后的梯度和更新。
        cases[name] = compare(
            gold, {key: local_step[key] for key in ("grad", "updated")}
        )
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "npu"), default="cpu")
    parser.add_argument("--split", type=int, choices=range(1, 8), default=2)
    parser.add_argument(
        "--profile", action="store_true", help="另采一轮，只定位事件，不做性能验收"
    )
    args = parser.parse_args()
    rank = int(os.getenv("RANK", "0"))
    local = int(os.getenv("LOCAL_RANK", "0"))
    size = int(os.getenv("WORLD_SIZE", "1"))
    if size not in (1, 2) or int(os.getenv("LOCAL_WORLD_SIZE", size)) != size:
        parser.error("该练习只支持单机单进程或单机双进程")
    torch.set_num_threads(1)
    plugin = select_npu(local) if args.device == "npu" else None
    device = f"npu:{local}" if plugin else "cpu"
    backend = "hccl" if plugin else "gloo"
    env = {"torch": str(torch.__version__), "device": args.device, "world_size": size}
    if plugin:
        env["torch_npu"] = str(plugin.__version__)
        env["hardware"] = torch.npu.get_device_name(local)
    if size == 2:
        env.update(backend=backend, split=[args.split, 8 - args.split])
        dist.init_process_group(backend=backend, timeout=timedelta(seconds=90))
    try:
        cases = check(device, rank, size, args.split)
        if args.profile:
            profiler = plugin.profiler if plugin else torch.profiler
            path = (
                Path(__file__).resolve().parents[1]
                / "results"
                / "ascend"
                / f"rank{rank}"
            )
            path.mkdir(parents=True, exist_ok=True)
            # 让后端选择本机支持的活动。只在本地保留 trace。
            with profiler.profile(
                on_trace_ready=profiler.tensorboard_trace_handler(str(path))
            ) as trace:
                check(device, rank, size, args.split)
                if plugin:
                    torch.npu.synchronize()
                trace.step()
        if rank == 0:
            print(json.dumps({"env": env, "max_abs": cases}, indent=2))
        target = cases["same" if size == 1 else "weighted"]
        if not all(error <= 1e-4 for error in target.values()):
            raise SystemExit("基线误差超出本例阈值，请检查输入和计算链，暂不比较速度。")
    finally:
        if dist.is_initialized():
            dist.destroy_process_group()


if __name__ == "__main__":
    main()
