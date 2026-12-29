"""用法示例 python3 labs/run.py 03 或 python3 labs/run.py 07 --uneven。"""

import argparse
import json
import platform

import torch
from tiny import OUT, init


def parse_lengths(text):
    """调度模拟用字母 A–Z 标记请求，限制长度以便手推。"""
    try:
        lengths = [int(part) for part in text.split(",")]
    except ValueError as error:
        raise argparse.ArgumentTypeError("请用逗号分隔整数，如 1,1,2,2,6,8") from error
    if len(lengths) > 26 or any(not 1 <= n <= 128 for n in lengths):
        raise argparse.ArgumentTypeError("最多 26 条请求，每条生成 1–128 个 token")
    return lengths


def run():
    parser = argparse.ArgumentParser(description="从词元到集群 · 每周实验。周数可写 1 或 01。")
    parser.add_argument("week", type=int, choices=range(1, 13))
    parser.add_argument("--tag", default="base", help="本轮报告名，由字母、数字、- 和 _ 组成")
    parser.add_argument(
        "--isolated",
        action="store_true",
        help="03 · 把验收权重另存到 results/runs/，需配合非默认 --tag",
    )
    for flag, typ, hint in [
        ("number", int, "01 · 四位数 0..9999"),
        ("steps", int, "02 / 03 / 04 · 训练步数"),
        ("lr", float, "02 · 学习率"),
        ("seed", int, "03 · 数据集与模型随机种子"),
        ("rank", int, "04 · 低秩维数 1..48"),
        ("tile", int, "05 / 06 · 分块长度 1..4096"),
        ("rank0", int, "07 · 从 8 条样本中分给 rank 0 的条数 1..7"),
        ("parts", int, "08 · 分片数 1,2,4,8"),
        ("prompt", int, "09 · 提示 token 数 6..96"),
        ("new", int, "09 · 生成长度 1..32"),
        ("bits", int, "10 · 对称量化位宽 4 或 8"),
        ("lengths", parse_lengths, "11 · 自定输出长度和到达顺序，如 1,1,2,2,6,8"),
        ("slots", int, "11 · 1..6 个请求槽"),
        ("block", int, "11 · 缓存块长 1..64"),
        ("requests", int, "12 · 每组请求数 4..500"),
        ("concurrency", int, "12 · 高并发组 2..8"),
        ("repeat", int, "12 · 重复轮次 1..10"),
    ]:
        parser.add_argument("--" + flag, type=typ, default=argparse.SUPPRESS, help=hint)
    for f, hint in [
        ("reset-opt", "03 · 恢复时丢掉优化器状态作为反例"),
        ("profile", "06 · 采集一次 CPU profiler"),
        ("uneven", "07 · 每个 rank 的样本量改为 2 和 6"),
        ("no-cache", "12 · 每一步都重算整个前缀"),
    ]:
        parser.add_argument("--" + f, action="store_true", default=argparse.SUPPRESS, help=hint)
    opts = vars(parser.parse_args())
    w, tag = opts.pop("week"), opts.pop("tag")
    isolated = opts.pop("isolated")
    if isolated and (w != 3 or tag.casefold() == "base"):
        parser.error("--isolated 只用于第 3 周，请同时指定非默认 --tag，例如 --tag gate")
    if not tag or len(tag) > 64 or not tag.replace("-", "x").replace("_", "x").isalnum():
        parser.error("--tag 只接受最多 64 个字母、数字、- 和 _")
    bounds = {
        "number": (0, 9999),
        "steps": (2, 5000),
        "lr": (0, 0.1),
        "seed": (0, 2**31 - 1),
        "rank": (1, 48),
        "tile": (1, 4096),
        "rank0": (1, 7),
        "prompt": (6, 96),
        "new": (1, 32),
        "slots": (1, 6),
        "block": (1, 64),
        "requests": (4, 500),
        "concurrency": (2, 8),
        "repeat": (1, 10),
    }
    for name, (lo, hi) in bounds.items():
        if name in opts and not lo <= opts[name] <= hi:
            parser.error(f"{name} 应在 {lo} 与 {hi} 之间")
    if opts.get("bits", 8) not in (4, 8) or opts.get("parts", 2) not in (1, 2, 4, 8):
        parser.error("可选 bits 为 4/8，parts 为 1/2/4/8")
    if "rank0" in opts and "uneven" in opts:
        parser.error("--rank0 和 --uneven 只选一个，后者固定为 2 + 6")
    import inspect

    import inference
    import service
    import systems
    import training

    mod = training if w <= 4 else systems if w <= 8 else inference if w <= 11 else service
    experiment = getattr(mod, f"w{w:02}")
    bad = set(opts) - set(inspect.signature(experiment).parameters)
    if bad:
        parser.error(f"W{w:02} 不接受 {bad}，可选参数为 {inspect.signature(experiment)}")
    init()
    OUT.mkdir(exist_ok=True, parents=True)
    prefix = OUT / f"w{w:02}-{tag}"
    params = inspect.signature(experiment).bind(**opts)
    params.apply_defaults()
    if w == 12:
        opts["save_to"] = prefix
    if isolated:
        opts["save_to"] = OUT / "runs" / prefix.name
    result = experiment(**opts)
    info = {
        "week": w,
        "params": {
            k: v for k, v in params.arguments.items() if k != "save_to" and v is not None
        },
        "env": {
            "torch": str(torch.__version__),
            "python": platform.python_version(),
            "os": platform.system(),
            "arch": platform.machine(),
            "device": "cpu",
            "torch_threads": 1,
        },
        "result": result,
    }
    encoded = json.dumps(info, indent=2, ensure_ascii=False, allow_nan=False)
    file = prefix.with_suffix(".json")
    file.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    print(f"已写入 results/{file.name}")


if __name__ == "__main__":
    run()
