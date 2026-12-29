"""六个论文机制的纸笔实验。只用标准库，不加载引擎。输入和时间均为教学设定。

在学习包根目录运行 python3 labs/frontier.py all，也可只选 fa4、fsdp、moe、roll、rag、pd。
论文图号、固定版本的上游代码以及省略的环节见 Frontier.md。
"""

import argparse
import json
from inspect import signature


def rescale(score, threshold):
    """FA4 的一行。分数已换到以 2 为底的指数坐标，第一块为 [2, 1]。"""
    old = 2
    old_sum = 1 + 2 ** (1 - old)
    # 只有跨过阈值才提高基准。新分数无论如何都要进入分母。
    anchor = score if score - old > threshold else old
    old_scale = 2.0 ** (old - anchor)
    weight = 2.0 ** (score - anchor)
    probability = weight / (old_sum * old_scale + weight)
    return {
        "score": score,
        "threshold": threshold,
        "anchor": anchor,
        "old_scale": old_scale,
        "probability": probability,
    }


def shard(order, block):
    """两卡等长切一条缓冲区。A、C 逐元素可切，检查 B 的完整块是否被切开。"""
    sizes = {"A": 6, "B": 12, "C": 2}
    if sorted(order) != sorted(sizes) or block <= 0 or sizes["B"] % block:
        raise ValueError("A、B、C 各出现一次，块长须整除 12")
    edge = sum(sizes.values()) // 2
    start = sum(sizes[t] for t in order[: order.index("B")])
    left = max(0, min(sizes["B"], edge - start))
    return {
        "order": order,
        "block": block,
        "edge": edge,
        "b_parts": [left, sizes["B"] - left],
        "aligned": left % block == 0,
    }


def overlap(transfers, stream):
    """一条传输线和一条计算线，按顺序处理。每块计算 3 ms。"""
    arrivals = []
    time = 0
    for duration in transfers:
        time += duration
        arrivals.append(time)
    # 串行版等到全部传完，流水版只等当前块和上一次计算。
    free = 0 if stream else time
    starts = []
    for ready in arrivals:
        start = max(ready, free)
        starts.append(start)
        free = start + 3
    return {
        "stream": stream,
        "transfer_ms": transfers,
        "arrivals": arrivals,
        "starts": starts,
        "finish": free,
    }


def tail_batches(grouped, overhead=0):
    """只模拟提示级调度。时长是同一提示抽样组完成所需的虚构时间单位。"""
    durations = [2, 3, 4, 12, 3, 4, 5, 11, 4, 5, 6, 10]
    prompts = list(range(len(durations)))
    rounds, deferred = [], []
    if not grouped:
        rounds = [prompts[i : i + 3] for i in range(0, 12, 3)]
    else:
        for i in range(0, 12, 4):
            # 回放完成顺序。先收齐三组，剩下的只保留提示 ID。
            finished = sorted(prompts[i : i + 4], key=lambda idx: durations[idx])
            rounds.append(finished[:3])
            deferred.append(finished[3])
        # 长轮重采样。为隔离调度效应，假设新策略下重跑所需时长不变。
        rounds.append(deferred)
    barriers = [max(durations[i] for i in batch) for batch in rounds]
    return {
        "accepted": rounds,
        "restarted": [durations[i] for i in deferred],
        "barriers": barriers,
        "overhead": overhead,
        "total": sum(barriers) + overhead,
    }


def reuse(reorder, same_header):
    """缓存为 ABC，检索排名为 BAD。只允许同一作用域内精确相同的连续前缀。"""
    size = {"A": 1200, "B": 800, "D": 500}
    cached, priority = "ABC", "BAD"
    # 已知 AB 是可复用候选。现实中还需要上下文索引和顺序敏感性检查。
    order = "ABD" if reorder else priority
    hit = 0
    if same_header:
        for old, new in zip(cached, order, strict=True):
            if old != new:
                break
            hit += size[new]
    hint = 20 if reorder else 0
    return {
        "order": order,
        "priority": priority,
        "same_header": same_header,
        "hit": hit,
        "hint": hint,
        "uncached": sum(size.values()) - hit + hint,
    }


def capacity(prefill_cards, link_rps):
    """8 张卡的稳态容量上界。把 KV 带宽折算为每秒能传几条完整请求。"""
    if not 1 <= prefill_cards <= 7 or link_rps <= 0:
        raise ValueError("两池都要有卡，链路容量必须为正")
    prefill = 2 * prefill_cards
    decode = 6 * (8 - prefill_cards)
    return {
        "prefill_cards": prefill_cards,
        "decode_cards": 8 - prefill_cards,
        "prefill": prefill,
        "decode": decode,
        "link": link_rps,
        "rate": min(prefill, decode, link_rps),
    }


# 每节都先复现基线，再改一项，最后用第三组检查结论的边界。
CASES = {
    "fa4": (rescale, [(5, 0), (5, 8), (11, 8)]),
    "fsdp": (shard, [("ACB", 4), ("ABC", 4), ("ABC", 6)]),
    "moe": (overlap, [([2, 2, 2], False), ([2, 2, 2], True), ([2, 2, 9], True)]),
    "roll": (tail_batches, [(False, 0), (True, 0), (True, 12)]),
    "rag": (reuse, [(False, True), (True, True), (True, False)]),
    "pd": (capacity, [(4, 24), (6, 24), (6, 8)]),
}


def run(name):
    """把这次实际使用的参数名随结果列出，方便在编辑器里直接改一个值。"""
    function, inputs = CASES[name]
    rows = []
    for values in inputs:
        params = signature(function).bind(*values).arguments
        arguments = ", ".join(f"{key}={value!r}" for key, value in params.items())
        call = f"{function.__name__}({arguments})"
        rows.append({"call": call, **function(**params)})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=["all", *CASES])
    lesson = parser.parse_args().lesson
    data = {name: run(name) for name in CASES} if lesson == "all" else run(lesson)
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))
