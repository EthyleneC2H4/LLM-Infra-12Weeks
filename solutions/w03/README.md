# W03 · 丢掉优化器，正确率还能一样吗

[回到本周](../../weeks/03.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[数据与评测](../../topics.md#data)**　[数据去重](../../topics.md#dedup) · [断点恢复](../../topics.md#resume)

## 先猜一次

两次训练开始时权重相同，训练结束时整串正确率也相同。能证明断点恢复正确吗？

- A · 能，只看最终正确率即可
- B · 能，只要训练了相同步数
- C · 还要看下一批输入、优化器和参数差异

<details>
<summary>只看提示</summary>

如果两个模型对正确答案分别给了 51% 和 99% 的概率，整串正确率能区分它们吗？

</details>

<details>
<summary>核对判断</summary>

**C**　一个离散指标会把许多不同的参数状态映射成同一个分数。这里故意只丢弃 AdamW 状态，观察两条轨迹从哪里分开。

</details>

## D · 去重的时机决定了验证集能否保密

[参考实现](solution.py) 先按首次出现顺序保留唯一 ID，再按照 `n_train` 切片。`["A","B","A","C","B","D"]` 如果在第 2 项后直接切开，A、B 同时出现在两边。去重后训练为 A、B，验证为 C、D。用 `set` 直接转列表会丢掉约定的顺序。

```bash
python3 solutions/w03/solution.py
python3 labs/check.py 03 --reference
```

## A 和 B · 定义数据边界

完全相同的抓取记录可按内容哈希去重。只改了页脚的两份网页是近重复。若同一题的一份进入训练、另一份留给验证，便有泄漏风险。当前练习只识别**完全相同的 ID**。真实数据还应按来源或题目家族分组，检查跨集合近重复。[CS336 数据讲义](https://cs336.stanford.edu/lectures/?trace=lecture_14)

每卡 4 条 × 128 个位置 × 累积 8 次 × 数据并行度 2 = 8,192 个目标 token。若有 padding 或答案掩码，应按有效标签计数。一个 tensor-parallel 组共同处理同一批，切开同一个矩阵不增加样本数。[并行指南](https://github.com/NVIDIA/Megatron-LM/blob/main/docs/user-guide/parallelism-guide.md)

## C · 真正恢复训练

同一批 2,336 条原始记录有 32 个跨集合重复 ID。去重后 2,048 条训练、256 条验证，交集为空。比较连续 140 步和第 70 步存盘再训练 70 步。

| 种子与恢复分支 | 参数最大绝对差 | 恢复后全序列 CE | 答案 CE | 整串正确率 |
|---|---:|---:|---:|---:|
| [42，完整恢复](../../examples/w03/w03-base.json) | 0 | 0.94377 | 0.01148 | 100% |
| [42，重置优化器](../../examples/w03/w03-noopt.json) | 0.145025 | 0.94036 | 0.00599 | 100% |
| [7，完整恢复](../../examples/w03/w03-alt.json) | 0 | 0.94061 | 0.01324 | 100% |
| [7，重置优化器](../../examples/w03/w03-altreset.json) | 0.130426 | 0.93690 | 0.00703 | 100% |

第二行答案 CE 甚至更小，却没有沿原轨迹继续。做恢复测试时，先检查相同起点与下一批样本，再比较更新后的参数。只加载模型适合开启新的优化过程。继续原训练则应保存模型、优化器、步数、随机数与采样器状态。若使用调度器、梯度缩放器或断在梯度累积中途，还要保存其状态或从完整更新边界恢复。[本地保存与恢复](../../labs/training.py) · [PyTorch 指南](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html) · [TorchTitan 的 Trainer.train](https://github.com/pytorch/torchtitan/blob/main/torchtitan/trainer.py)

```bash
python3 labs/run.py 03 --seed 7 --tag alt --isolated
python3 labs/run.py 03 --seed 7 --reset-opt --tag altreset --isolated
```

这两次把权重分别存入 `results/runs/w03-alt/` 和 `results/runs/w03-altreset/`。共用基座保持原样，报告仍在 `results/`。可以把两个 JSON 一起放进[实验对照表](../../index.html#w03-readout)。

## 加练 · 对齐横轴再画训练曲线

运行 `python3 labs/budget.py`。每条记录有 10 个有效目标。两次实验复用初始化、学习率和样本顺序，每隔 512 条记录评估同一份验证集。横轴是累计目标 token 数。[实现](../../labs/budget.py) · [逐点记录](../../examples/w03/budget.json)

| 目标 token | 0 | 5,120 | 10,240 | 15,360 | 20,480 |
|---|---:|---:|---:|---:|---:|
| batch 16 的答案 CE | 2.819 | 1.636 | 0.132 | 0.036 | 0.021 |
| batch 32 的答案 CE | 2.819 | 1.854 | 1.332 | 0.252 | 0.067 |

batch 16 做了 128 次更新，batch 32 只做了 64 次。两组终点整串都全对，半程却相差很远。结论只限本次固定学习率与 token 预算。再用 [Pythia 两个训练快照](../../examples/w03/pythia.json) 对照真实英文文本，平均 CE 从约 11.17 降到 4.03。不能将不同分词器的 CE 直接排名。

[回到 W03 实验](../../weeks/03.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
