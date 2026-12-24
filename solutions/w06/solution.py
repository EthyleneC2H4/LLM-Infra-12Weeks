"""W06 · 每行减去自己的最大值，概率不变，指数却有了上界。"""

import torch


def w06(scores: torch.Tensor) -> torch.Tensor:
    """逐行 softmax。输入二维张量，每行至少一个有限值，允许用 -inf 遮罩。"""
    if scores.ndim != 2 or scores.shape[1] == 0:
        raise ValueError("需要有列的二维分数表")
    row_max = scores.amax(dim=1, keepdim=True)
    if not torch.isfinite(row_max).all():
        raise ValueError("行最大值必须有限，请检查是否遮住了整行")
    weights = (scores - row_max).exp()
    return weights / weights.sum(dim=1, keepdim=True)


if __name__ == "__main__":
    x = torch.tensor([[1000.0, 1001.0], [-9999.0, -9999.0], [0.0, -torch.inf]])
    print("直接求指数", x.exp())
    print("稳定的概率", w06(x))
    print("行和", w06(x).sum(dim=1))
    torch.testing.assert_close(w06(x), w06(x + 17))
