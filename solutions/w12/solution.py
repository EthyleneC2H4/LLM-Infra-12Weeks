"""W12 · 从一串带时间的事件里找到首枚和末枚有效 token。"""

from collections.abc import Iterable


def w12(
    sent_ms: float, events: Iterable[tuple[float, int | None]]
) -> tuple[float, float | None]:
    """每条有效事件恰好含一个 token，事件按非递减的毫秒时间戳到达。"""
    first = None
    count = 0
    previous = sent_ms
    for time_ms, token_id in events:
        if time_ms < previous:
            raise ValueError("请检查时间单位、时钟和事件顺序")
        previous = time_ms
        if token_id is None:
            continue
        if first is None:
            first = time_ms
        last = time_ms
        count += 1

    if first is None:
        raise ValueError("没有收到有效 token")
    ttft = first - sent_ms
    tpot = (last - first) / (count - 1) if count > 1 else None
    return ttft, tpot


if __name__ == "__main__":
    events = [(8, None), (40, 0), (60, 7), (100, 3), (105, None)]
    print("三枚 token", w12(0, events))
    print("只有一枚", w12(0, events[:2]))
