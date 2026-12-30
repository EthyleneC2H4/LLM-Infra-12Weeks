"""各函数可单独复制到 Python 3。只用标准库，图中数字与下载的笔记本共用这些计算。"""


def shift(index):
    text = "^0317=0317;"
    x, y = text[:-1], text[1:]
    return x, y, x[index], y[index]


def accumulate(clear):
    # 三个独立的前向计算，参数 w 固定为 2。损失 (w - y)² / 2 的梯度是 w - y。
    w, grad = 2, 0
    history = []
    for y in [1, 0, 1]:
        if clear:
            grad = 0
        grad += w - y
        history.append(grad)
    return history


def resume(momentum):
    # 简化的动量 SGD，步长 0.1，恢复时的参数为 1。
    weight = 1.0
    history = [weight]
    for grad in [1, 1]:
        momentum = 0.9 * momentum + grad
        weight -= 0.1 * momentum
        history.append(round(weight, 4))
    return history


def supervise(skip):
    text = "^4082=2804;"
    inputs, targets = text[:-1], text[1:]
    labels = "·" * skip + targets[skip:]  # · 表示忽略该位置的损失
    return inputs, labels, len(targets) - skip


def footprint(moments):
    # FP32 参数与梯度各一份。再给每个参数留出 0、1 或 2 份优化器状态。
    one_copy = 45_024 * 4
    return one_copy, one_copy * moments, one_copy * (2 + moments)


def online_softmax(score):
    from math import exp

    # 已经读了一个分数 2，对应的值为 10。新分数对应的值为 20。
    peak = max(2, score)
    old = exp(2 - peak)
    new = exp(score - peak)
    result = (old * 10 + new * 20) / (old + new)
    return round(old, 4), round(new, 4), round(result, 4)


def split(n_left):
    # 8 枚有效词元，两组内每枚词元的梯度分别为 1 和 3。
    n_right = 8 - n_left
    by_rank = (1 + 3) / 2
    by_token = (n_left * 1 + n_right * 3) / 8
    return n_right, by_rank, by_token


def route(destinations):
    # 每个字符是一枚词元的目标专家编号。每枚只去一处。
    loads = [destinations.count(str(i)) for i in range(4)]
    mean = sum(loads) / len(loads)
    return loads, max(loads) / mean


def cache(step):
    # 提示有 6 枚。第 1 次前向处理整个提示，此后每次只送入上一枚输出。
    length = 6 + (step - 1)
    bytes_per_token = 2 * 2 * 4 * 12 * 4  # K/V、层、头、每头维度、FP32
    return length, length * bytes_per_token


def quantize(bits):
    # 对称量化。两个权重共享比例，零点固定为 0。
    weights = [0.25, 2.0]
    limit = 2 ** (bits - 1) - 1
    scale = max(map(abs, weights)) / limit
    code = round(weights[0] / scale)
    restored = code * scale
    return (
        round(scale, 6),
        code,
        round(restored, 6),
        round(abs(restored - weights[0]), 6),
    )


def admit(short):
    # A、B、C 同时到达，都在等两个槽。A 要 6 轮，B 要 1–6 轮，C 要 2 轮。
    fixed_start = max(6, short) + 1
    refill_start = min(6, short) + 1
    return fixed_start, refill_start, fixed_start - refill_start


def latency(queue):
    # 毫秒。客户端从 0 开始计时。等到服务后，首枚耗时 8，之后每隔 3 到一枚。
    arrivals = [queue + 8 + 3 * i for i in range(5)]
    ttft = arrivals[0]
    tpot = (arrivals[-1] - arrivals[0]) / (len(arrivals) - 1)
    return arrivals, ttft, tpot
