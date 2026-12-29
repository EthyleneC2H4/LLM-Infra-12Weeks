# W07 · 同步成功，答案仍可能不对

[回到本周](../../weeks/07.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[并行与通信](../../topics.md#parallel)**　[有效词元加权](../../topics.md#weighting) · [DDP](../../topics.md#ddp)

## 先猜一次

两个 rank 的局部平均损失是 1 和 3，有效 token 数分别是 2 和 6。全局按 token 平均是多少？

- A · 2.0
- B · 2.5
- C · 3.0

<details>
<summary>只看提示</summary>

先算两个 rank 各自的损失总和，再数一共监督了几枚 token。

</details>

<details>
<summary>核对判断</summary>

**B**　恢复总和得到 2×1 + 6×3 = 20，共 8 个 token。把两个均值平分，只适用于两边有效数量相等的特殊情形。

</details>

## D · 让每个有效 token 有同样的权重

[参考实现](solution.py) 只维护损失总和与有效数量。循环里先跳过空 rank，再乘权重。即使空 rank 提供 `NaN`，也不会因 `0 × NaN` 污染整个指标。全部为空时，平均值没有定义，显式报错。

```bash
python3 solutions/w07/solution.py
python3 labs/check.py 07 --reference
```

这里要分清两件事。`w07` 汇总日志。若要让默认 DDP 的**梯度**也等同全局 token 均值，设进程数为 R，每个 rank 的局部平均损失应乘 `R × 本地有效数 / 全局有效数` 后再反传。2+6 的因子就是 0.5 和 1.5。[W07 实际反向](../../labs/systems.py) · [DDP 机制](https://docs.pytorch.org/tutorials/intermediate/ddp_tutorial.html)

真实分布式训练中，空 rank 也得参加通信。可以先计算本地有监督项的 **sum**，用归约后的有效总数归一化，再乘 R。全局有效数为零时所有 rank 一起跳过。这能避开先求空集均值产生的 NaN。

## A 和 B · 把一次归约拆开

```text
                         rank 0        rank 1
起点                     [1,2]         [3,4]
求和 reduce-scatter      [4]           [6]
接 all-gather            [4,6]         [4,6]
求和 all-reduce 的结果    [4,6]         [4,6]
```

上图是求和语义。平均还需除以 2。训练时间线可以这样画。

```text
建进程组 → 分数据 → 前向 → 反向末层 → 反向前层 → 等待最后的归约 → 更新
                            └ 梯度桶就绪 → 通信 ───┘
```

第一批梯度桶准备好后，有机会与余下反向计算重叠。能否重叠以及重叠多久，要看时间线。[集合通信](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html) · [CS336 L7](https://cs336.stanford.edu/lectures/?trace=lecture_07)

## C · 检查整个梯度向量

| 分配 | 两个本地 CE | 同步后范数 | 直接平均最大误差 | 加权后最大误差 |
|---|---|---:|---:|---:|
| [4+4](../../examples/w07/w07-base.json) | 2.50889 / 2.57026 | 1.12927 | 4.47 × 10⁻⁸ | 4.47 × 10⁻⁸ |
| [2+6](../../examples/w07/w07-unequal.json) | 2.50434 / 2.55132 | 1.23133 | 0.06269 | 3.73 × 10⁻⁸ |

两个不同向量也能有相同范数，例如 [1,0] 与 [0,1]。因此本实验拼接每个参数的梯度，与无 DDP 的 8 条样本参考结果逐元素对比。这里每条样本的有效长度相同，才可以用样本数替代 token 数。该表来自两个本地 Gloo 进程，未测 NCCL 带宽。[PyTorch 进程示例](https://github.com/pytorch/examples/blob/main/distributed/ddp/example.py)

## 加练 · 何时转向 FSDP

如果单卡连完整优化器状态都装不下，先评估全分片。把每层计算前的参数 all-gather 和反向的 reduce-scatter 标在时间线上，同时标出聚合期间的峰值。只看分片后的常驻大小会漏算这段开销。[FSDP2](https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html)

[回到 W07 实验](../../weeks/07.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
