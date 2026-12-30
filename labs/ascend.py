"""七份训推排障练习。只读合成样例和课程实测，用 Python 标准库复算。"""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples"


def read(path):
    return json.loads((DATA / path).read_text(encoding="utf-8"))


def percentile(values, p):
    """最近秩。缺样本没有分位数，一个输出词元也没有解码间隔。"""
    return sorted(values)[math.ceil(p * len(values)) - 1] if values else None


def per_token(first_ms, last_ms, count):
    if count <= 1 or last_ms <= first_ms:
        return None
    return (last_ms - first_ms) / (count - 1)


def align():
    # 三轮保持初始化不变。记录的是四个检查点相对 CPU 金标准的最大绝对误差。
    cases = read("ascend/device.json")["max_abs"]
    rows = []
    for name in ("same", "labels", "features"):
        diff = cases[name]
        first = next(
            (k for k in ("logits", "loss", "grad", "updated") if diff[k] > 1e-4), "无"
        )
        rows.append({"first": first, **diff})
    return rows


def measure(*, ttft_limit=6.0, tpot_limit=0.30, directory=DATA / "w12"):
    """比较三种服务配置。逐请求判断两个目标，再除以同一组不重叠的测量窗口。"""
    groups = []
    for run_name, parallel in (("cached", 1), ("cached", 4), ("plain", 4)):
        root = directory / ("w12-" + run_name)

        def records(kind, root=root, parallel=parallel):
            with open(f"{root}-{kind}.csv", newline="", encoding="utf-8") as stream:
                return [
                    r
                    for r in csv.DictReader(stream)
                    if int(r["concurrency"]) == parallel
                    and int(r["input_tokens"]) == 64
                ]

        raw, summary = records("raw"), records("summary")
        windows = {r["run"]: r for r in summary}
        if (
            not raw
            or len(windows) != len(summary)
            or set(windows) != {r["run"] for r in raw}
            or len({(r["run"], r["request"]) for r in raw}) != len(raw)
        ):
            raise ValueError(
                "请提供同一负载的逐请求记录及对应汇总，检查轮次、并发和请求编号"
            )
        for k, batch in windows.items():
            if sum(r["run"] == k for r in raw) != int(batch["success"]) or any(
                r["cache"] != str(run_name == "cached") for r in raw if r["run"] == k
            ):
                raise ValueError("请求数或缓存开关与配置不符")
        wall = sum(float(r["wall_s"]) for r in summary)
        if not math.isfinite(wall) or wall <= 0:
            raise ValueError("需要正的测量窗口")
        hits = 0
        ttfts, tpots, queue = [], [], []
        for row in raw:
            first, last = float(row["ttft_ms"]), float(row["last_token_ms"])
            wait = float(row["queue_ms"])
            count = int(row["token_count"])
            if (
                count < 1
                or not all(math.isfinite(x) and x >= 0 for x in (first, last, wait))
                or last < first
            ):
                raise ValueError("存在无效的 token 数或时间戳")
            tpot = per_token(first, last, count)
            ttfts.append(first)
            queue.append(wait)
            if tpot is not None:
                tpots.append(tpot)
                hits += first <= ttft_limit and tpot <= tpot_limit
        groups.append(
            {
                "concurrency": parallel,
                "cache": run_name == "cached",
                "requests": len(raw),
                "valid_tpot": len(tpots),
                "hits": hits,
                "wall_s": round(wall, 5),
                "ttft_p95": round(percentile(ttfts, 0.95), 4),
                "ttft_p99": round(percentile(ttfts, 0.99), 4),
                "queue_p95": round(percentile(queue, 0.95), 4),
                "tpot_p95": round(percentile(tpots, 0.95), 4) if tpots else None,
                "goodput": round(hits / wall, 2),
            }
        )
    return groups


def reuse(*, bandwidth=1024.0, fixed_ms=1.0, trace=None):
    """用实测前向时间和假设的有效带宽，估算串行读回与重算的代价。"""
    sample = read("ascend/qwen-prefix.json") if trace is None else trace
    full = sample["full_median_ms"]
    tail = sample["suffix_median_ms"]
    mib = sample["kv_bytes"] / 2**20
    if not all(math.isfinite(t) and t > 0 for t in (full, tail, mib)):
        raise ValueError("请核对耗时和缓存字节数")
    if sample["same_top1"] is not True or not 0 <= sample["max_abs_last_round"] <= 1e-3:
        raise ValueError("先校验两条前向路径的分数")
    if not (
        bandwidth > 0
        and fixed_ms >= 0
        and math.isfinite(bandwidth)
        and math.isfinite(fixed_ms)
    ):
        raise ValueError("带宽须为正，固定开销不能为负")
    if not 0 < sample["reused"] < sample["prompt_tokens"]:
        raise ValueError("完整前向和后缀前向都需要有效输入")
    rows = []
    for speed in (None, bandwidth, bandwidth / 64):
        extra = (fixed_ms + 1000 * mib / speed) if speed else 0
        cost = tail + extra if speed else full
        saved = full - cost
        margin = full - tail - fixed_ms
        rows.append(
            {
                "reused_tokens": sample["reused"] if speed else 0,
                "payload_mib": mib if speed else 0,
                "bandwidth_mib_s": speed,
                "transfer_ms": round(extra, 3),
                "reuse_path_ms": round(cost, 3),
                "saved_ms": round(saved, 3),
                "prefer": "读回" if saved > 0 else "重算",
                "break_even_mib_s": round(1000 * mib / margin, 3)
                if margin > 0
                else None,
            }
        )
    return rows


def split():
    """集中到达 4 条请求。P 发首枚，传输一条 KV，D 再产 4 枚。三段各有一个串行工位。"""
    rows = []
    for copy_ms in (1, 8, 16):
        p_free = link_free = d_free = 0
        events = []
        for index in range(4):
            p_free += 8
            link_free = max(link_free, p_free) + copy_ms
            d_start = max(link_free, d_free)
            d_free = d_start + 4 * 2
            events.append(
                {
                    "id": index,
                    "first_ms": p_free,
                    "kv_ready_ms": link_free,
                    "second_ms": d_start + 2,
                    "last_ms": d_free,
                    "gap_ms": d_start + 2 - p_free,
                    "tpot_ms": per_token(p_free, d_free, 5),
                }
            )
        rows.append(
            {
                "copy_ms": copy_ms,
                "last_ttft": events[-1]["first_ms"],
                "last_gap": events[-1]["gap_ms"],
                "last_tpot": events[-1]["tpot_ms"],
                "wall_ms": d_free,
                "events": events,
            }
        )
    return rows


def train():
    """到齐才能开始一轮简化规约。把预先等待与真正传输分开。"""
    snapshots = read("ascend/gloo.json")["max_abs"]
    rows = []
    for left, right, comm in [(5, 11, 3), (5, 5, 3), (5, 11, 1)]:
        finish = max(left, right) + comm
        rows.append(
            {
                "arrive_ms": [left, right],
                "early_wait_ms": max(left, right) - left,
                "comm_ms": comm,
                "rank0_span": finish - left,
                "finish_ms": finish,
                "equal_error": snapshots["equal"]["grad"],
                "weighted_error": snapshots["weighted"]["grad"],
            }
        )
    return rows


def tile(*, length=1003):
    """教学模型：FP16 每 16 项一组。保护区内的值只能留在局部缓冲区。"""
    if not 1 <= length <= 100000:
        raise ValueError("长度须在 1…100000 内")
    rows = []
    for size, guard in [(128, False), (128, True), (64, True)]:
        original = list(range(length))
        canary = -99
        output = [canary] * (length + 16)
        moved = 0
        for start in range(0, length, size):
            valid = min(size, length - start)
            padded = math.ceil(valid / 16) * 16
            # 本地补零，绝不从真实输入读越界。无保护的写回也只触及预留的哨兵区。
            local = original[start : start + valid] + [0] * (padded - valid)
            result = [v + 1 for v in local]
            count = valid if guard else padded
            output[start : start + count] = result[:count]
            moved += padded
        rows.append(
            {
                "tile": size,
                "iterations": math.ceil(length / size),
                "last_valid": valid,
                "padded_slots": moved - length,
                "valid_output_ok": output[:length] == [v + 1 for v in original],
                "overwrites": sum(v != canary for v in output[length:]),
                "double_buffer_bytes": 2 * 3 * size * 2,
            }
        )
    return rows


def rollout():
    """从同一 SFT 检查点的三份报告还原有效更新数。"""
    rows = []
    for directory in ("longer", "explore", "hotter"):
        report = read(f"qwen/{directory}/rl.json")
        t = report["train"]
        if t["source_run"] != "longer" or t["parent"] != "sft":
            raise ValueError("比较起点必须相同")
        effective = sum(len(set(step["scores"])) > 1 for step in t["trace"])
        if t["updates"] != effective or t["steps"] != len(t["trace"]):
            raise ValueError("更新数与逐组奖励不符")
        rows.append(
            {
                "temperature": t["temperature"],
                "groups": t["steps"],
                "effective": effective,
                "skipped": t["steps"] - effective,
                "updates_per_min": round(60 * effective / t["seconds"], 3),
                "route_correct": report["metrics"]["route_exact"],
                "dev_n": report["metrics"]["n"],
            }
        )
    return rows


TASKS = {
    "align": align,
    "measure": measure,
    "reuse": reuse,
    "split": split,
    "train": train,
    "tile": tile,
    "rollout": rollout,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["all", *TASKS])
    parser.add_argument("--case", type=int, choices=(1, 2, 3))
    parser.add_argument("--ttft", type=float, help="measure 的首枚上限，毫秒")
    parser.add_argument("--tpot", type=float, help="measure 的后续间隔上限，毫秒")
    parser.add_argument(
        "--bandwidth", type=float, help="reuse 第 2 组的有效 MiB/s，第 3 组取其 1/64"
    )
    parser.add_argument("--trace", type=Path, help="reuse 的 ascend_prefix.py 输出")
    parser.add_argument("--length", type=int, help="tile 的元素数")
    args = parser.parse_args()
    for task, flags in {
        "measure": ("ttft", "tpot"),
        "reuse": ("bandwidth", "trace"),
        "tile": ("length",),
    }.items():
        for name in flags:
            value = getattr(args, name)
            if value is not None and args.task != task:
                parser.error(f"--{name} 只用于 {task}")
            if isinstance(value, float) and (not math.isfinite(value) or value <= 0):
                parser.error("参数应为有限正数")
    opts = {}
    if args.ttft:
        opts["ttft_limit"] = args.ttft
    if args.tpot:
        opts["tpot_limit"] = args.tpot
    if args.bandwidth:
        opts["bandwidth"] = args.bandwidth
    if args.trace:
        opts["trace"] = json.loads(args.trace.read_text(encoding="utf-8"))
    if args.length is not None:
        opts["length"] = args.length
    if args.task == "all" and args.case:
        parser.error("指定 --case 时请选择一份练习")
    names = TASKS if args.task == "all" else [args.task]
    data = {name: TASKS[name](**opts) for name in names}
    result = data if args.task == "all" else data[args.task]
    print(
        json.dumps(
            result[args.case - 1] if args.case else result,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
