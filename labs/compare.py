"""W12 · 对齐两种缓存策略的原始请求，核对每轮统计，生成对比表。"""

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
METRICS = (
    "ttft_ms_50",
    "ttft_ms_95",
    "tpot_ms_50",
    "tpot_ms_95",
    "queue_ms_95",
    "output_tokens_s",
)


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return tuple(int(r[k]) for k in ["run", "input_tokens", "concurrency"])


def read(root, tag, cache):
    prefix = root / f"w12-{tag}"
    meta = json.loads(prefix.with_suffix(".json").read_text())
    data = rows(root / f"w12-{tag}-raw.csv")
    stats = rows(root / f"w12-{tag}-summary.csv")
    table = defaultdict(list)
    outputs = {}
    for r in data:
        assert r["cache"] == str(cache)
        k = key(r)
        i = (*k, int(r["request"]))
        assert i not in outputs
        outputs[i] = r["output"]
        n = int(r["token_count"])
        assert n == meta["result"]["output_tokens_per_request"] and n > 1
        assert len(r["output"]) == n
        assert math.isclose(
            float(r["last_token_ms"]) - float(r["ttft_ms"]),
            (n - 1) * float(r["tpot_ms"]),
            abs_tol=1e-6,
        )
        table[k].append(r)
    groups = defaultdict(list)
    expected = {
        (run, length, c)
        for run in range(1, meta["params"]["repeat"] + 1)
        for length in (6, 64)
        for c in (1, meta["params"]["concurrency"])
    }
    assert set(table) == expected == {key(r) for r in stats}
    assert len(stats) == len(expected)
    for r in stats:
        assert r["cache"] == str(cache)
        k = key(r)
        batch = table[k]
        assert len(batch) == meta["params"]["requests"] == int(r["success"])
        assert sum(int(q["token_count"]) for q in batch) == int(r["tokens"])
        assert abs(int(r["tokens"]) / float(r["wall_s"]) - float(r["output_tokens_s"])) < 0.051
        for m in METRICS[:-1]:
            col, pct = m.rsplit("_", 1)
            ordered = sorted(float(x[col]) for x in batch)
            value = ordered[math.ceil(len(ordered) * int(pct) / 100) - 1]
            assert abs(value - float(r[m])) < 0.000051, (k, m, value, r[m])
        groups[k[1:]].append(r)
    return meta, outputs, groups


def report(root):
    a, out1, on = read(root, "cached", True)
    b, out2, off = read(root, "plain", False)
    for name in ["requests", "concurrency", "repeat"]:
        assert a["params"][name] == b["params"][name], "请用相同的请求数、并发和轮次重测"
    assert a["env"] == b["env"]
    assert all(a["result"][k] == b["result"][k] for k in ("seed", "base_steps"))
    assert set(out1) == set(out2)
    diffs = sum(out1[k] != out2[k] for k in out1)
    txt = [
        f"配对 {len(out1)} 个请求，输出不一致 {diffs} 个。每组 {a['params']['requests']} 条，表内为 {a['params']['repeat']} 轮各项指标的中位数。时间单位为 ms，吞吐单位为输出 token/s。",
        "",
        "| 输入 | 并发 | KV | TTFT P50 | TTFT P95 | TPOT P50 | TPOT P95 | 排队 P95 | 吞吐 |",
        "|---:|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for n, c in sorted(on):
        for label, group in [("开", on), ("关", off)]:
            ms = [median(float(r[m]) for r in group[n, c]) for m in METRICS]
            vals = [f"{x:.4f}" for x in ms[:-1]] + [f"{ms[-1]:.1f}"]
            txt.append(f"| {n} | {c} | {label} | " + " | ".join(vals) + " |")
    txt += [
        "",
        "[开启缓存的逐轮统计](w12-cached-summary.csv) · [关闭缓存的逐轮统计](w12-plain-summary.csv)",
    ]
    return "\n".join(txt), diffs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="使用随包附带的样例，仅读取")
    use_example = parser.parse_args().example
    folder = ROOT / ("examples/w12" if use_example else "results")
    try:
        text, mismatch = report(folder)
    except FileNotFoundError as exc:
        raise SystemExit(
            f"尚缺 {Path(exc.filename).name}，请先运行第 12 周的两条压测命令，或加 --example。"
        ) from exc
    print(text)
    if not use_example:
        (folder / "w12-report.md").write_text(
            "# 本机推理对照\n\n" + text + "\n", encoding="utf-8"
        )
    if mismatch:
        raise SystemExit("存在输出差异，请先检查相同编号的原始结果和模型版本。")
