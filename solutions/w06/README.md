# W06 · 让指数不再溢出

[回到本周](../../weeks/06.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[GPU 与算子](../../topics.md#gpu)**　[在线 softmax](../../topics.md#softmax) · [矩阵分块](../../topics.md#tile)

## 先猜一次

第一块分数为 [1, 2]，第二块为 [5]。读到第二块时，旧分母要乘什么？

- A · exp(5−2)
- B · 二分之一
- C · exp(2−5)

<details>
<summary>只看提示</summary>

把 exp(x−2) 改写成 exp(x−5)，需要放大还是缩小旧项？

</details>

<details>
<summary>核对判断</summary>

**C**　旧分母按最大值 2 计量，新基准是 5。原来的每一项从 exp(x−2) 变成 exp(x−5)，因此要缩小到 exp(−3) 倍。

</details>

## D · 分数整体平移，概率不变

[参考实现](solution.py) 先沿每行找最大值，用 `keepdim=True` 保留 `[行数,1]`，再逐行相减、取指数、归一化。对有限分数而言，最大项成为 `exp(0) = 1`，不会因为整行都很负而得到 0/0。

```bash
python3 solutions/w06/solution.py
python3 labs/check.py 06 --reference
```

| 输入行 | 先减最大值 | 输出概率 |
|---|---|---|
| [1000, 1001] | [−1, 0] | 约 [0.2689, 0.7311] |
| [−9999, −9999] | [0, 0] | [0.5, 0.5] |
| [0, −∞] | [0, −∞] | [1, 0] |

若整行都是 −∞，这道题没有一个合法的候选位置。代码选择抛出异常，提醒检查掩码。固定每行加 17 后，`torch.testing.assert_close` 仍应通过。[数值稳定 softmax](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html)

## A 和 B · 分块后该留下什么

```text
全量   Q × Kᵀ → 整张分数表 → softmax → 加权 V
分块   K₁,V₁ → m₁,z₁,u₁ → 合并 K₂,V₂ → m₂,z₂,u₂ → u₂ / z₂
               最大值、分母、未除分母的加权和
```

旧分母为 `exp(−1) + 1`。新分母为 `(exp(−1)+1) × exp(−3) + 1 ≈ 1.0681`。各块直接平均会让每块分到一样多的概率，忽略了两块权重差异。分子也要乘同一校正因子。[本地 tiled_attention](../../labs/systems.py) · [Triton 融合注意力](https://github.com/triton-lang/triton/blob/main/python/tutorials/06-fused-attention.py)

## C · 理论元素数与实测误差分列

| tile | 全量分数元素 | 最大单块元素 | 最大绝对误差 |
|---|---:|---:|---:|
| [16](../../examples/w06/w06-t16.json) | 16,129 | 2,032 | 4.17 × 10⁻⁷ |
| [7](../../examples/w06/w06-t7.json) | 16,129 | 889 | 7.15 × 10⁻⁷ |

127 个位置按 7 分块有 19 块。每块两次矩阵乘，一次算分数，一次加权 V，所以这次 CPU profile 中 `aten::mm` 为 38 次。代码同时持有全量参考，只能比较分数块尺寸，不能从上表推出内存峰值或 GPU 加速倍数。

把 [Triton Add](https://github.com/triton-lang/triton/blob/main/python/tutorials/01-vector-add.py) 里的 `program_id` 对应到上一周块号，`offsets` 对应元素下标，加载和写回都要使用 `offsets < n_elements` 的掩码。

## 加练 · 亲自量一次首次调用

```bash
python3 labs/compile_demo.py --backend eager
python3 labs/compile_demo.py --backend inductor
```

Python 函数 → 图捕获 → 后端优化与可能的融合 → 生成并执行 kernel。`eager` 后端用于隔离图捕获路径，`inductor` 用于观察真实后端编译。[PyTorch 教程](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html)

[本机 Inductor 记录](../../examples/w06/compile-inductor.json) 中首次约 6,131 ms，预热中位约 0.363 ms，普通执行约 0.376 ms。先看[代码](../../labs/compile_demo.py)中的正确性断言，再谈时间。第一次含初始化和可能的编译，重复运行可能命中磁盘缓存。差距很小时需要重复采样。[图捕获对照](../../examples/w06/compile-eager.json)

[回到 W06 实验](../../weeks/06.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
