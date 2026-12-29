# W01 · 一个切片，十个预测

[回到本周](../../weeks/01.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[模型基础](../../topics.md#model)**　[下一词预测](../../topics.md#next) · [因果掩码](../../topics.md#causal)

## 先猜一次

输入 `^0017=`，希望模型复制四位数字。完整样本中，等号这个输入位置对应哪个标签？

- A · `=`
- B · 第一位 `0`
- C · 最后一位 `7`

<details>
<summary>只看提示</summary>

把输入和标签写成上下两排。等号下方应该是原始序列里紧跟在它后面的字符。

</details>

<details>
<summary>核对判断</summary>

**B**　输入位置 i 监督的是原序列 i+1。先把问题写成一行字，一步都不用猜索引。

</details>

## D · 两个切片就够了

[参考实现](solution.py) 让 `ids[:-1]` 与 `ids[1:]` 并排走。两个切片都从同一份原始序列取值，输入不被改写。若只有一个 token，就没有下一项可监督，直接提示输入太短。

```bash
python3 solutions/w01/solution.py
python3 labs/check.py 01 --reference
```

试试最短输入 `[8,0]`。它给出 `([8],[0])`。数字 0 是词表中的合法元素。不要写 `if token` 过滤它，第 12 周还会遇到同一个问题。

## A 和 B · 把请求还原成一张图

```text
原文 → 分词器 → ID [B,T] → 词嵌入 [B,T,D] → 两层 decoder
       → 每位置的分数 [B,T,V] → 取最后一个有效位置 → 选下一个 ID → 回传

位置    0 1 2 3 4 5 6 7 8 9
输入    ^ 4 0 8 2 = 4 0 8 2
标签    4 0 8 2 = 4 0 8 2 ;
                  ↑
              这里预测首位
```

`B` 为批中序列数，`T` 为输入位置数，`D` 为表示宽度，`V` 为词表大小。训练例子从 11 个字符得到 10 对，整批从 `[2,10]` 到 `[2,10,48]` 再到 `[2,10,13]`。生成开始时只有前 6 个位置，因此直接取第 5 行的分数，行号从 0 开始。下一步的输入要等刚选出的 ID。[字符表与模型](../../labs/tiny.py) · [实测](../../examples/w01/w01-base.json)

## C · 检查有没有偷看答案

| 对照 | 下标 5 的目标 | 改掉第 6–9 位后的前缀最大分数差 |
|---|---|---:|
| [4082](../../examples/w01/w01-base.json) | 4 | 0 |
| [0017](../../examples/w01/w01-zero.json) | 0 | 0 |

这项对照发现的是未来位置是否影响了当前计算。即使随机初始化的模型也应该通过。它不能证明模型学会了复制。再改等号之前的输入，作为允许发生变化的对照。[实验函数 w01](../../labs/training.py)

读 [Karpathy 的 gpt.py](https://github.com/karpathy/ng-video-lecture/blob/master/gpt.py)，按 `get_batch` 找移位、`Head.forward` 找下三角遮罩、`generate` 找最后一行。不要在已经内部移位的模型上把标签再移一次。

## 加练 · 换真实分词器

[Qwen 中文样本](../../examples/w01/qwen-tokenizer.json) 的“大模型推理为什么慢？”切成 6 枚，[英文样本](../../examples/w01/qwen-en.json) 的 “Why is LLM inference slow?” 切成 7 枚。它们都能解码回原文。两句话无法推出哪种语言普遍更省 token。可用 [qwen_probe.py](../../labs/qwen_probe.py) 比较末尾多一个空格的结果。

[回到 W01 实验](../../weeks/01.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
