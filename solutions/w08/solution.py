"""W08 · 两层之间的轴，正好是一层的列、下一层的行。"""

import torch
from torch.nn import functional as F


def w08(x: torch.Tensor, w1: torch.Tensor, w2: torch.Tensor, parts: int) -> torch.Tensor:
    """模拟等宽张量并行。每块都贡献到完整输出，因此最后按元素相加。"""
    hidden = w1.shape[1]
    if hidden != w2.shape[0]:
        raise ValueError("两层中间宽度不一致")
    if parts <= 0 or hidden == 0 or hidden % parts:
        raise ValueError("中间宽度必须能等分成指定的片数")

    columns = w1.chunk(parts, dim=1)
    rows = w2.chunk(parts, dim=0)
    contributions = []
    for left, right in zip(columns, rows, strict=True):
        local_hidden = F.gelu(x @ left)
        contributions.append(local_hidden @ right)
    return torch.stack(contributions).sum(dim=0)


if __name__ == "__main__":
    # GELU(t) - GELU(-t) = t。四个隐单元拼出熟悉的 x0 + 2*x1。
    x = torch.tensor([[1.0, 2.0], [3.0, -1.0]])
    first = torch.tensor([[1.0, 0.0, -1.0, 0.0], [0.0, 1.0, 0.0, -1.0]])
    second = torch.tensor([[1.0], [2.0], [-1.0], [-2.0]])
    for parts in [1, 2, 4]:
        print(parts, "片", w08(x, first, second, parts).flatten().tolist())
