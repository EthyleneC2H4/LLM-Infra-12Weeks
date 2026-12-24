"""W06 加练 · 同一个逐元素函数，分别测首次调用、预热和普通执行。"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

import torch


def gated(x):
    return x * x.sigmoid() + 0.25


def time_call(fn, x):
    """使用墙钟时间。异步设备在计时区间两端同步。"""
    if x.is_cuda:
        torch.cuda.synchronize()
    start = perf_counter()
    y = fn(x)
    if x.is_cuda:
        torch.cuda.synchronize()
    return y, (perf_counter() - start) * 1000


@torch.inference_mode()
def compare(device: str, backend: str) -> dict:
    torch.manual_seed(42)
    torch.set_num_threads(1)
    x = torch.randn(512, 512, device=device)
    expected = gated(x)
    compiled = torch.compile(gated, backend=backend, fullgraph=True)
    actual, first = time_call(compiled, x)
    torch.testing.assert_close(actual, expected, atol=1e-5, rtol=1e-5)

    for _ in range(5):
        gated(x)
        compiled(x)
    eager_times, compiled_times = [], []
    for _ in range(21):
        eager_times.append(time_call(gated, x)[1])
        compiled_times.append(time_call(compiled, x)[1])
    return {
        "torch": str(torch.__version__),
        "device": device,
        "backend": backend,
        "first_ms": first,
        "warm_ms": median(compiled_times),
        "eager_ms": median(eager_times),
        "max_abs": (actual - expected).abs().max().item(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--backend", choices=["inductor", "eager"], default="inductor")
    args = parser.parse_args()
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("此环境没有可用的 CUDA 设备，请选择 cpu")
    if sys.platform == "darwin" and args.backend == "inductor":
        # 部分 macOS 工具链只把 C++ 头文件放在 SDK 中。只给本次编译补路径。
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        headers = Path(sdk) / "usr/include/c++/v1"
        if (headers / "algorithm").is_file():
            os.environ.setdefault("SDKROOT", sdk)
            os.environ.setdefault("CPLUS_INCLUDE_PATH", str(headers))
    print(json.dumps(compare(args.device, args.backend), indent=2))
