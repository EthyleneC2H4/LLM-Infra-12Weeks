"""W12 加练 · 从同一条请求读出 TTFT 和排队时间，按两项门槛计算达标吞吐。"""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def summarize(rows, wall_s, ttft_limit, tpot_limit):
    """一次实验的一组成功请求。P95 用 nearest-rank，等于阈值也算达标。"""
    if not rows or wall_s <= 0:
        raise ValueError("至少需要一条成功请求和正的组耗时")
    ordered = sorted(rows, key=lambda row: row["ttft_ms"])
    index = math.ceil(0.95 * len(ordered)) - 1
    qualified = sum(
        row["ttft_ms"] <= ttft_limit and row["tpot_ms"] <= tpot_limit for row in rows
    )
    return {
        "requests": len(rows),
        "p95_request": ordered[index],
        "qualified": qualified,
        "wall_s": wall_s,
        "goodput_rps": qualified / wall_s,
    }


def load_group(folder, tag, run, length, concurrency):
    """只混合条件完全相同的记录。吞吐的分母从逐轮统计读取。"""

    def select(suffix):
        file = folder / f"w12-{tag}-{suffix}.csv"
        with file.open(encoding="utf-8", newline="") as stream:
            return [
                row
                for row in csv.DictReader(stream)
                if int(row["run"]) == run
                and int(row["input_tokens"]) == length
                and int(row["concurrency"]) == concurrency
            ]

    stats = select("summary")
    raw = select("raw")
    if len(stats) != 1 or not raw or len(raw) != int(stats[0]["success"]):
        raise ValueError("找不到唯一且完整的分组，请核对 run、输入长度、并发和样本数")
    rows = []
    for row in raw:
        rows.append(
            {
                "request": int(row["request"]),
                "ttft_ms": float(row["ttft_ms"]),
                "tpot_ms": float(row["tpot_ms"]),
                "queue_ms": float(row["queue_ms"]),
                "last_token_ms": float(row["last_token_ms"]),
                "token_count": int(row["token_count"]),
            }
        )
    return rows, float(stats[0]["wall_s"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "examples" / "w12")
    parser.add_argument("--tag", default="cached")
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--length", type=int, default=64)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--ttft", type=float, default=6.0, help="首 token 上限，毫秒")
    parser.add_argument("--tpot", type=float, default=0.3, help="首 token 以后平均上限，毫秒")
    args = parser.parse_args()
    try:
        batch, duration = load_group(
            args.folder, args.tag, args.run, args.length, args.concurrency
        )
        print(json.dumps(summarize(batch, duration, args.ttft, args.tpot), indent=2))
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
