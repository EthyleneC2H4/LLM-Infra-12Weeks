# W04 · 把第一个答案留给等号来预测

[回到本周](../../weeks/04.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[后训练](../../topics.md#post)**　[损失掩码](../../topics.md#mask) · [可验证奖励](../../topics.md#rlvr) · [DPO](../../topics.md#dpo)

## 先猜一次

输入序列以 6 个提示 token 开头，标签已经左移一位。应该屏蔽多少个目标？

- A · 5 个
- B · 6 个
- C · 7 个

<details>
<summary>只看提示</summary>

把标签向左移一格，找到第一位回答落在了哪个输入位置下面。

</details>

<details>
<summary>核对判断</summary>

**A**　第 6 个输入位置面对的目标已经是答案的第一位。掩码的边界属于标签坐标。

</details>

## D · 同一条样本，两种检查

[参考实现](solution.py) 包含 `w04` 与 `correct_reverse`。前者返回一个新列表，后者把四位数当字符串处理，要求答案精确匹配结束符。不要先转成整数，`0017` 里的两个零也要计分。

```bash
python3 solutions/w04/solution.py
python3 labs/check.py 04 --reference
```

```text
样本    ^ 4 0 8 2 = 2 8 0 4 ;
输入    ^ 4 0 8 2 = 2 8 0 4
标签    4 0 8 2 = 2 8 0 4 ;
掩码后  · · · · · 2 8 0 4 ;     · = -100
```

`^4082=` 配 `2804;` 得 1 分，配 `4082;`、`2804` 或多余空格都得 0 分。再试 `^0017=` 配 `7100;`。如果训练器会自行移位，只对原始标签做掩码，以免模型错学两个位置之后的目标。[忽略标签](https://docs.pytorch.org/docs/2.11/generated/torch.nn.CrossEntropyLoss.html) · [SFTTrainer](https://huggingface.co/docs/trl/en/sft_trainer)

## A 和 B · 三条训练路径

| 方法 | 例子与反馈 | 需要准备 |
|---|---|---|
| SFT | 同一个提示，指定正确回答 `2804;` | 示范数据与监督标签。[SFT](https://huggingface.co/docs/trl/en/sft_trainer) |
| DPO | chosen 为 `2804;`，rejected 为 `4082;` | 典型做法使用偏好对及参考策略对数概率，可预计算。[DPO](https://huggingface.co/docs/trl/en/dpo_trainer) |
| 在线可验证奖励 | 对同一提示采多个候选，由倒序验证器打分 | 采样推理、奖励计算、策略更新和权重同步。[GRPO](https://huggingface.co/docs/trl/en/grpo_trainer) |

```text
策略 v0 → 同提示采样若干答案 → 逐条打分 → 计算组内相对信号
   ↑                                            │
   └──── 同步新权重，进入下一轮 ← 更新策略 ←─────┘
```

整组都答错时，二元奖励相同，组内比较没有区分度。可先用容易题检查奖励逻辑，再调采样或题目难度。这里实跑的是 LoRA 监督微调和独立规则判分，图中策略循环是设计练习。

## C · 算清新增参数

对于 `in → out` 的线性层，低秩增量需要 `r × (in + out)` 个权重。本例两层，每层改 QKV 的 `48 → 144` 和输出的 `48 → 48`，合计 `2 × r × (192 + 96) = 576r`。[本地 LowRank](../../labs/training.py) · [PEFT 实现](https://github.com/huggingface/peft/blob/main/src/peft/tuners/lora/layer.py)

| 配置 | 可训练参数 | 原复制任务 | 新倒序任务 |
|---|---:|---:|---:|
| 原基座 | 0 | 100% | 0.391% |
| [rank 2](../../examples/w04/w04-r2.json) | 1,152 | 1.562% | 1.562% |
| [rank 8](../../examples/w04/w04-base.json) | 4,608 | 0% | 53.125% |

**先查任务是否冲突。** 同一个 `^4082=` 被要求同时回答 `4082;` 与 `2804;`，除回文外二者互斥。冻结的基座经逐参数比对未改动。卸掉适配器即可回到复制任务。更好的双任务实验会给提示加入明确的任务标志。

## 第一关 · 交一份可复现的记录

第一部分用 [W03 的种子 7 对照](../w03/README.md) 展示零重叠、恢复误差与两项 CE。第二部分交上面的掩码、判分反例与两种 rank 的结果。最后在 [verl 的 GRPO 配置](https://github.com/verl-project/verl/blob/main/examples/grpo_trainer/run_qwen2_5_vl_7b_fsdp.sh) 找 `actor_rollout_ref.rollout.n` 与 `actor_rollout_ref.actor.optim.lr`。前者调每条提示的候选数，后者调策略优化器步幅。

[回到 W04 实验](../../weeks/04.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
