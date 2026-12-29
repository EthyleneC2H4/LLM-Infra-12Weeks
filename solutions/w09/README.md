# W09 · 输出了五枚，缓存里只有四枚

[回到本周](../../weeks/09.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[推理与缓存](../../topics.md#inference)**　[KV Cache](../../topics.md#kv) · [GQA](../../topics.md#gqa) · [Decode](../../topics.md#decode)

## 先猜一次

提示长度为 6，生成了 5 枚新 token，恰好停在这里。最后一次前向保留了多少个位置的 KV？

- A · 5
- B · 10
- C · 11

<details>
<summary>只看提示</summary>

最后一枚输出被选中后，有没有再送回模型进行下一次前向？

</details>

<details>
<summary>核对判断</summary>

**B**　第五枚 token 是最后一次前向的输出。它尚未作为输入进入下一轮。

</details>

## D · 先记每枚成本，再统计实际驻留量

[参考实现](solution.py) 使用 `2 × L × Hkv × Dhead × 元素字节数`。开头的 2 对应 K 和 V。不同请求长度直接相加，前提是无共享、无滑窗、无页内空洞，所有层使用相同的键值头数。

```bash
python3 solutions/w09/solution.py
python3 labs/check.py 09 --reference
```

| 模型形状 | 每枚 KV | 4,096 枚 |
|---|---:|---:|
| 本地 2 层、4 头、12 维、FP32 | 768 B | 仅算式外推为 3 MiB，模型上限 128 |
| [Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/config.json) 的 24 层、2 个 KV 头、64 维、16 位 | 12 KiB | 48 MiB |
| 假设 32 层、8 个 KV 头、128 维、FP16 | 128 KiB | 512 MiB |

第二行的查询头有 14 个。把 14 代进 KV 头数，估算会大 7 倍。若该配置下有四条长度分别为 128、512、1,024、2,048 的请求，合计 3,712 枚，按 12 KiB/枚得 43.5 MiB。[Qwen 分词与配置记录](../../examples/w01/qwen-tokenizer.json)

## A 和 B · 三种优化分别省了什么

- FlashAttention 通过分块和在线归一化减少注意力中间量的读写。[分块实现](../../labs/systems.py)
- KV cache 复用历史 K、V，代价是保留这些张量。新查询仍需读取可见历史。[HF 缓存说明](https://huggingface.co/docs/transformers/en/cache_explanation)
- 推测解码先提出候选，再让目标模型验证。有机会在一轮验证中接受多个 token，收益要扣掉提议和拒绝的成本。[李宏毅的推测解码视频](https://www.youtube.com/watch?v=MAbGgsWKrg8)

## C · 同样的输出，追两条路径

| 第几次前向 | 全量输入长度 | 缓存路径送入 | 已缓存位置 | KV 字节 | 新输出 |
|---|---:|---|---:|---:|---|
| 1 | 6 | `^4082=` | 6 | 4,608 | 4 |
| 2 | 7 | 4 | 7 | 5,376 | 0 |
| 3 | 8 | 0 | 8 | 6,144 | 8 |
| 4 | 9 | 8 | 9 | 6,912 | 2 |
| 5 | 10 | 2 | 10 | 7,680 | `;` |

[默认日志](../../examples/w09/w09-base.json) 两条路径产生相同 token，逐步 logits 最大差约 1.43 × 10⁻⁶。若输入已经缓存 6 位，下一枚查询的绝对位置是 6。直接拿普通的 1×7 左上角三角掩码会错误地挡住历史。读 [Block.forward](../../labs/tiny.py) 的 `qi`，再看 [nanochat 的 KVCache](https://github.com/karpathy/nanochat/blob/master/nanochat/engine.py) 如何追踪位置。

先只改提示长度。两组都生成 5 枚 token。提示从 6 枚变成 64 枚时，末次前向的缓存从 10 个位置升至 68 个位置，占用从 7,680 B 升至 52,224 B。差值正好是 `58 × 768 B`。[64 入、5 出](../../examples/w09/w09-p64.json)

第 7 小时再固定提示长度 64，把输出改为 8 枚。最后一轮已有 71 个位置，共 54,528 B。长提示只用于检查形状和路径一致性。[64 入、8 出](../../examples/w09/w09-long.json)

## 加练 · 比较误差的来源

[运行 Pythia 与 Qwen 实验](../../labs/README.md)。[Pythia 实测](../../examples/w03/pythia.json) 中，训练后模型的首选 token 一致，FP32 最大分数差约 0.00478，未通过逐元素容差。把模型张量转成双精度后，最大差约 3.38 × 10⁻¹⁴。这个变化提示精度敏感。更换模型、设备和输入时都要重新检验。

[回到 W09 实验](../../weeks/09.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
