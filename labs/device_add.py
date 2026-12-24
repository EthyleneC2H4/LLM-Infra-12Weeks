"""W05 加练 · 相同输入、相同正确性检查，区分整条路径和设备事件。"""

import argparse
import json
from statistics import median
from time import perf_counter

import torch


def backend_for(name):
    if name == "cpu":
        return None
    if name == "npu":
        try:
            import torch_npu  # noqa: F401  注册 torch.npu
        except ImportError as error:
            raise SystemExit("需要安装与本机 CANN 配套的 torch_npu") from error
    backend = getattr(torch, name)
    if not backend.is_available():
        raise SystemExit(f"找不到 {name} 设备，先用 --device cpu 练习校验")
    return backend


def measure(device: str, length: int) -> dict:
    torch.manual_seed(42)
    torch.set_num_threads(1)
    backend = backend_for(device)
    a, b = torch.randn(length), torch.randn(length)
    expected = a + b

    def round_trip():
        return (a.to(device) + b.to(device)).cpu()

    result = round_trip()
    torch.testing.assert_close(result, expected, rtol=1e-5, atol=1e-6)
    for _ in range(5):
        round_trip()
    whole = []
    for _ in range(21):
        if backend:
            backend.synchronize()
        start = perf_counter()
        round_trip()
        if backend:
            backend.synchronize()
        whole.append((perf_counter() - start) * 1e6)

    # 输入已在设备上，输出提前分配。CPU 没有对应的加速器事件。
    device_us = None
    if backend:
        x, y = a.to(device), b.to(device)
        out = torch.empty_like(x)
        begin = backend.Event(enable_timing=True)
        end = backend.Event(enable_timing=True)
        times = []
        for _ in range(21):
            begin.record()
            torch.add(x, y, out=out)
            end.record()
            backend.synchronize()
            times.append(begin.elapsed_time(end) * 1000)
        device_us = median(times)
    return {
        "torch": str(torch.__version__),
        "device": device,
        "length": length,
        "max_abs": (result - expected).abs().max().item(),
        "whole_us": median(whole),
        "device_us": device_us,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cpu", "cuda", "npu"], default="cpu")
    parser.add_argument("--length", type=int, default=1003)
    args = parser.parse_args()
    if args.length <= 0:
        parser.error("长度必须为正")
    print(json.dumps(measure(args.device, args.length), indent=2))
