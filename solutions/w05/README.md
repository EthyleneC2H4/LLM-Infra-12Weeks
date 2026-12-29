# W05 · 算术强度与最后一块

[回到本周](../../weeks/05.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[GPU 与算子](../../topics.md#gpu)**　[算术强度](../../topics.md#intensity) · [显存估算](../../topics.md#memory)

## 先猜一次

长度 1,003 的向量，块长从 128 改为 64。最后共有多少个无效位置？

- A · 10
- B · 21
- C · 42

<details>
<summary>只看提示</summary>

分别把 1003 向上补到 128 和 64 的整数倍，再减回 1003。

</details>

<details>
<summary>核对判断</summary>

**B**　两种配置都覆盖了 1,024 个位置。真正要减的是有效长度，与块数是否翻倍无关。

</details>

## D · 只用三行算清一次矩阵乘

[参考实现](solution.py) 采用 `A[M,K] @ B[K,N]` 记法。每个输出来自 K 次乘加，每次乘加约 2 FLOPs。理想情况下读 `M×K + K×N` 个元素，写 `M×N` 个元素。乘上元素字宽才得到字节。[Roofline 教材](https://jax-ml.github.io/scaling-book/roofline)

```bash
python3 solutions/w05/solution.py
python3 labs/check.py 05 --reference
```

| M、K、N | 元素宽度 | FLOPs | 理想流量 B | FLOPs/B |
|---|---:|---:|---:|---:|
| 1、512、512 | 4 | 524,288 | 1,052,672 | 0.498 |
| 128、512、512 | 4 | 67,108,864 | 1,572,864 | 42.667 |
| 1、512、512 | 2 | 524,288 | 526,336 | 0.996 |
| 128、512、512 | 2 | 67,108,864 | 786,432 | 85.333 |

```text
可达 FLOP/s                         示意，未按某张 GPU 定标
    ↑                  ┌────────────── 算力上限
    │                ╱
    │              ╱ 斜率对应带宽
    │            ╱
    └─────────────────────────────────→ FLOPs/B
         0.498    ─────────→   42.667     (FP32)
```

M 增大时更多输入行复用 B，点向右移。需要峰值算力、有效带宽与真实访存量才能判断是否跨过拐点。示意图里的拐点没有数值含义。

## A 和 B · 训练显存与线程边界

[一次 AdamW 更新后的 CPU 张量账本](../../examples/w05/w05-base.json) 给出 45,024 个 FP32 参数。权重共 180,096 B，即约 0.171753 MiB 或 0.000168 GiB。等大的梯度再占 180,096 B。两份矩估计共 360,192 B，状态中还有 100 B 的步计数张量，合计 720,484 B。另需评估激活、临时工作区和内存池。[计数过程](../../labs/systems.py)

```text
块 0   0 … 127       全部保留
块 7   896 … 1002    保留 107 个
       1003 … 1023   屏蔽 21 个
```

## C · 在纸上审一遍越界条件

[NVIDIA vectorAdd](https://github.com/NVIDIA/cuda-samples/blob/master/cpp/0_Introduction/vectorAdd/vectorAdd.cu) 以线程索引定位元素。`i < n` 才能读写，`i <= n` 会多访问一个位置。换成 [64 大小的块](../../examples/w05/w05-t64.json) 后，最后一个块从 960 开始，43 个位置有效，仍有 21 个无效。

## 加练 · 同一个加法，分开两种计时

先运行 `python3 labs/device_add.py --device cpu --length 1003`。本次 [CPU 记录](../../examples/w05/device-cpu.json) 最大绝对差为 0，设备事件项是空值。已有配套运行时再把设备换成 `cuda` 或 `npu`。

[计时代码](../../labs/device_add.py) 先预热，整条路径包含传输、分配、加法与回读。设备事件只包围已有设备输入和预分配输出上的加法。不要把两者相减直接当成纯传输时间。这里调用 PyTorch 算子，手写 CUDA/Ascend C 要另外验证索引与搬运。[CUDA Event](https://docs.pytorch.org/docs/stable/generated/torch.cuda.Event.html) · [TorchNPU 事件实现](https://github.com/Ascend/pytorch/blob/master/torch_npu/npu/streams.py)

[回到 W05 实验](../../weeks/05.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
