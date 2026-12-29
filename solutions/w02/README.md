# W02 · 梯度在，参数为什么没动

[回到本周](../../weeks/02.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[训练优化](../../topics.md#training)**　[反向传播](../../topics.md#autograd) · [优化器](../../topics.md#optim) · [学习率](../../topics.md#lr)

## 先猜一次

把学习率设为 0，仍然运行 backward 和 step。哪种结果合理？

- A · 梯度非零，权重保持不变
- B · 反向传播不再工作
- C · 每一步损失都会减少

<details>
<summary>只看提示</summary>

把 backward 和 step 分开看，学习率在哪一步才会影响参数？

</details>

<details>
<summary>核对判断</summary>

**A**　梯度描述当前位置的下降方向，实际移动还由优化器和学习率决定。[零学习率对照](../../examples/w02/w02-freeze.json)

</details>

## D · 把每个动作写成一行

[参考实现](solution.py) 依次进入训练模式、清上轮梯度、前向、计算平均交叉熵、反向、更新。最后的 `loss.item()` 是本次更新所用的数值。若想知道更新后的损失，需要重新前向一次。

```bash
python3 solutions/w02/solution.py
python3 labs/check.py 02 --reference
```

小例子让两个类别的初始分数都等于 0。初始平均损失恰为 `−log(1/2) ≈ 0.6931`，你可以在启动 Python 前写下第一个结果。把清梯度那行拿掉，第二步就会受到上一步的影响。[连续两步测试](../../labs/check.py)

## A 和 B · 因果遮罩与反向传播

```text
行是查询位置，列是键位置。● 表示可见
       0  1  2  3
    0  ●  ·  ·  ·
    1  ●  ●  ·  ·
    2  ●  ●  ●  ·
    3  ●  ●  ●  ●
```

多头让不同子空间分别汇总历史。残差给信号一条可直接相加的路径。归一化调整特征尺度。图中同一个变量经两条支路进入损失时，反向要加上两条路径的贡献。连续两个独立训练步通常需要先清空旧梯度。[本地 Block](../../labs/tiny.py) · [自动微分](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html)

## C · 固定 8 条样本做三个对照

```bash
python3 labs/run.py 02
python3 labs/run.py 02 --lr 0 --tag freeze
python3 labs/run.py 02 --lr 0.0004 --tag slow
```

| 学习率 | 第 1 / 20 / 60 步更新前 CE | 第 60 步梯度范数 | 更新后训练 / 留出整串正确率 |
|---|---|---:|---|
| [0](../../examples/w02/w02-freeze.json) | 2.780 / 2.780 / 2.780 | 1.376 | 0% / 0% |
| [0.0004](../../examples/w02/w02-slow.json) | 2.780 / 2.090 / 1.071 | 0.661 | 25% / 0% |
| [0.004](../../examples/w02/w02-base.json) | 2.780 / 0.383 / 0.212 | 0.030 | 100% / 0% |

三组的第一次前向相同。学习率改变后曲线分开，说明更新路径在起作用。即使完全记住这批的回答，随机前缀的下一位仍有不确定性。训练能记住、留出全错，下一步应扩大样本池再验证。

追 [train_gpt2.py](https://github.com/karpathy/build-nanogpt/blob/master/train_gpt2.py) 的 `CausalSelfAttention`、`clip_grad_norm_` 与 `optimizer.step`。本地 [train_step](../../labs/training.py) 还做了裁剪，日志记录的是裁剪前范数。

## 加练 · 给现代架构找两个具体差异

[本地模型](../../labs/tiny.py) 把可学习位置向量加进输入，并使用 LayerNorm。[nanochat 源码](https://github.com/karpathy/nanochat/blob/master/nanochat/gpt.py) 的 `apply_rotary_emb` 作用于 Q、K，`norm` 调用 RMSNorm。先指出位置和归一化改变了哪个张量，再讨论效果，不能凭读代码断定它一定更快。

[回到 W02 实验](../../weeks/02.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
