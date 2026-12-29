# W08 · 把一个网络变成能心算的式子

[回到本周](../../weeks/08.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[并行与通信](../../topics.md#parallel)**　[张量并行](../../topics.md#tp) · [FSDP](../../topics.md#fsdp) · [专家负载均衡](../../topics.md#balance)

## 先猜一次

W₁ 按列切、W₂ 按行切，各分片都输出形状 [16,8]。怎样还原目标输出 [16,8]？

- A · 逐元素相加
- B · 沿列拼接
- C · 把各片结果取平均

<details>
<summary>只看提示</summary>

先写出每片的输出形状。拼接会不会让最后一维变宽？

</details>

<details>
<summary>核对判断</summary>

**A**　每一片只累加一部分中间维度的贡献，输出维度已经完整。拼接会扩宽输出，平均会额外除以分片数。

</details>

## D · 一个可手算的两层网络

[参考实现](solution.py) 约定权重形状为 `[输入维,输出维]`。两次分块沿着相邻的同一条隐层轴，按片做 `GELU(X @ Aᵢ) @ Bᵢ`，最后求和。这种拆法依赖 GELU 按元素作用。若在中间加入跨分片维度的归一化，还需额外通信或统计量。

```bash
python3 solutions/w08/solution.py
python3 labs/check.py 08 --reference
```

例子把 `[x₀,x₁]` 投影成 `[x₀,x₁,−x₀,−x₁]`，再用 `[1,2,−1,−2]` 合并。根据 [GELU 定义](https://docs.pytorch.org/docs/stable/generated/torch.nn.GELU.html)，`GELU(t) = t Φ(t)`，而 `Φ(t)+Φ(−t)=1`，所以 `GELU(t)−GELU(−t)=t`。整个网络刚好变成 `x₀ + 2x₁`。

输入 [1,2] 得到 5，输入 [3,−1] 得到 1。还可以预言输入梯度是 [1,2]，用[梯度单测](../../tests/test_solutions.py)验证。浮点最后几位的差异交给容差处理。

## A 和 B · 五种切法

| 策略 | 切什么 | 副本与通信 | 一个代价 |
|---|---|---|---|
| DDP | 样本 | 每个 rank 一份模型，同步梯度 | 单卡要放得下整份状态 |
| FSDP | 模型状态 | 数据并行组内分片，按需聚合参数、分散梯度 | 有临时聚合峰值 |
| TP | 层内矩阵 | 各片算局部贡献，本例需相加 | 层内通信频繁 |
| PP | 连续层 | 每段持有不同层，发送激活和反向梯度 | 流水线填充与排空气泡 |
| EP | 专家集合 | 按路由分发 token 再合并，可用 all-to-all | 专家热点和通信偏斜 |

对照 [Megatron 并行指南](https://github.com/NVIDIA/Megatron-LM/blob/main/docs/user-guide/parallelism-guide.md) 与 [FSDP2](https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html)。按 Top-1 路由时，先把 token 按专家分组，分发到设备，做各自 FFN 后恢复原序。在 [token_dispatcher.py](https://github.com/NVIDIA/Megatron-LM/blob/main/megatron/core/transformer/moe/token_dispatcher.py) 找 `MoEAlltoAllTokenDispatcher` 的分发与合并路径。

## C · 先看局部形状，再看偏斜

两片时，每片取 W₁ 的 `[8,8]` 与 W₂ 的 `[8,8]`，局部中间激活 `[16,8]`。四片时两块权重变为 `[8,4]`、`[4,8]`，激活 `[16,4]`，局部输出仍是 `[16,8]`。[两片](../../examples/w08/w08-base.json) 和 [四片](../../examples/w08/w08-p4.json) 相加后的最大误差均约为 1.91 × 10⁻⁶。

平均都是 4 个 token，均匀分配的最大负载是 4，倾斜分配是 13。先查最忙专家与平均的比值 3.25，再看网络带宽和等待。训练状态太大先查 FSDP，单层太大先查 TP，专家拥挤先查路由分布和放置。这里使用单 CPU，无法直接得出多卡速度。

## 第二关 · 八设备并行方案

```text
副本 0    PP 段 0 [0,1]  ──激活──→  PP 段 1 [2,3]
副本 1    PP 段 0 [4,5]  ──激活──→  PP 段 1 [6,7]
每对方括号内 TP=2。对应分片 0↔4、1↔5、2↔6、3↔7 做 DP 同步。
```

段 1 要等第一批激活，段 0 也可能在流水线排空时等待。部署前把 TP 组优先放到高带宽互联内，再依据拓扑验证。[训练并行教材](https://jax-ml.github.io/scaling-book/training)

另两道验收题可用 [w05](../w05/solution.py) 和 [w07](../w07/solution.py) 复核。`[8,16] @ [16,32]` 在 FP16 口径下是 8,192 FLOPs、1,792 B，换 1 行是 1,024 FLOPs、1,120 B。两个 rank 有 3、9 个有效 token、均值 2、6 时，全局均值是 5。

[回到 W08 实验](../../weeks/08.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
