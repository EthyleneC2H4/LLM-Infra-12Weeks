"""W02 · 训练一步，把 loss 交给人，把梯度交给优化器。"""

import torch
from torch.nn import functional as F


def w02(net, opt, x, y) -> float:
    """更新一个分类器，返回用于这次反向传播的平均交叉熵。"""
    net.train()
    opt.zero_grad(set_to_none=True)
    logits = net(x)
    loss = F.cross_entropy(logits, y)
    loss.backward()
    opt.step()
    return loss.item()


if __name__ == "__main__":
    # 两个方向相反的点。零初始化让初始概率正好各一半。
    x = torch.tensor([[1.0], [-1.0]])
    y = torch.tensor([0, 1])
    for lr in [0.0, 0.05, 0.5]:
        model = torch.nn.Linear(1, 2, bias=False)
        torch.nn.init.zeros_(model.weight)
        optimizer = torch.optim.SGD(model.parameters(), lr=lr)
        losses = [w02(model, optimizer, x, y) for _ in range(4)]
        print(f"学习率 {lr:4.2f}   更新前 CE", [round(v, 4) for v in losses])
