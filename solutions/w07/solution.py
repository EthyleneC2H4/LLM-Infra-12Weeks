"""W07 · 先把每张卡的均值还原成总量，再对所有有效 token 求均值。"""


def w07(local_means: list[float], token_counts: list[int]) -> float:
    """汇总标量日志。训练时需要另外在 backward 之前处理权重。"""
    total_loss = 0.0
    total_tokens = 0
    for mean, count in zip(local_means, token_counts, strict=True):
        if count < 0:
            raise ValueError("有效 token 数不能为负数")
        if count == 0:
            # 空 rank 的均值可能是 NaN。先跳过，NaN × 0 仍然是 NaN。
            continue
        total_loss += mean * count
        total_tokens += count
    if total_tokens == 0:
        raise ValueError("全局没有可监督的 token")
    return total_loss / total_tokens


if __name__ == "__main__":
    means = [1.0, 3.0]
    for counts in [[4, 4], [2, 6], [0, 8]]:
        # 默认 DDP 除以进程数，因此给局部平均损失的系数要补回这个因子。
        factors = [len(counts) * n / sum(counts) for n in counts]
        print(counts, "全局均值", w07(means, counts), "反向前系数", factors)
