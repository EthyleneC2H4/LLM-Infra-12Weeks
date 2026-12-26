# 大模型训练、推理与 AI Infra

**12 周中文实作课** · 每周 6–8 小时 · 48 个课次 · 中英文视频 · CPU 核心实验

从一次流式请求出发，拆解模型如何选出下一个 token，训练一个小型 Transformer，再把同一份权重接入 SSE 服务。当上下文变长或并发上升时，**用户要等多久，时间花在哪一步？** 最后一周用实测数据回答这个问题。

[第 1 周](weeks/01.md) · [课程与教材](resources.md) · [视频课表](videos.md) · [实验手册](labs/README.md) · [题解](solutions/README.md) · [复盘](review.md)

## 选择入口

- **打开交互版**　有仓库访问权限时，用 **Code → Download ZIP** 下载并解压，或用下方命令克隆。双击根目录的 [`index.html`](index.html)，选择“开始第一课”。阅读、作答和查看内置样例不需要启动服务器。
- **直接在 GitHub 阅读**　从[分词与预测](weeks/01.md)开始，或按阶段进入[后训练](weeks/04.md)、[系统资源估算](weeks/05.md)、[推理和 KV 缓存](weeks/09.md)及[服务压测](weeks/12.md)。
- **动手跑实验**　按照[环境说明](labs/README.md)准备 Python 和 PyTorch。先写预测，再对照[实测样例](examples/README.md)检查假设。

```bash
git clone https://github.com/EthyleneC2H4/LLM-Infra-12Weeks.git
```

[![交互指南首页显示下一课、12 周进度和分阶段路线](guide/preview.png)](guide/README.md)

<details>
<summary>进度、视频停点、源码跳转和笔记备份</summary>

- **继续学习**　首页根据 48 个课次的勾选推荐下一步。芯片上 12 个区域对应 12 周，亮色代表当前周，四个小格分别记录 A 到 D。可以按学习阶段筛选，也能直接跳周。
- **找视频**　按 `⌘ K` 或 `Ctrl K` 搜课程、源码文件和关键词。周课和视频课表共享 36 个片段的观看标记。在周课点击“记录停点”，输入原片时间，首页就能续播。进度由你手动记录。
- **从视频到练习**　每个片段都有单独的作答框和可展开的核对提示。点击源码或实验字段可直接定位相关行。C 课先写预测，再并排比较两组实验，也可以读入自己生成的 JSON。D 课提供手算例子和本题测试。
- **边学边记**　随课回答和周记分开保存。移动仓库、换浏览器或换设备前，到“学习笔记”导出 JSON 备份，之后可在新位置导入。[说明与备份](guide/README.md)

可以任意命名克隆目录，请保留仓库内部的目录结构。打开本地 `index.html` 时，指南根据它的位置生成“复制含路径命令”和 VS Code、Cursor 跳转链接。未安装这两个编辑器也能在页面内读源码、复制路径。通过静态网站阅读时，指南提供仓库相对路径，请在本地克隆目录里运行命令。

</details>

## 今天先用 45 分钟

1. **先看 14 分钟。** 打开 [Karpathy 从零写 GPT，07:52–22:11](https://www.youtube.com/watch?v=kCc8FmEb1nY&t=472s)。看到数据分批结束就暂停。
2. **先猜再跑。** 给 `^4082=4082;` 写出错开一位的输入和目标。标出 `=` 所在位置应该预测哪个字符。假如两条这样的序列放在一批，词表有 13 项，输出是什么形状？
3. **打开终端对答案。** 在仓库根目录执行下面一行。这里的核心实验使用本机 Python 与 PyTorch，无需云账号或模型权重。[环境说明](labs/README.md)

```bash
python3 labs/run.py 01
```

接着看 [22:11–34:53](https://www.youtube.com/watch?v=kCc8FmEb1nY&t=1331s)。合上视频，解释训练时能一次预测多个位置，生成时却要等上一步。详细时间分配在[第一课](weeks/01.md)，这 45 分钟已包含在第 1 周。

## 先写自己的答案，再看参考实现

1. 在 [labs/my_lab.py](labs/my_lab.py) 里填写本周的一个函数。`python3 labs/check.py 01` 只检查你的答案，空白时会给提示。
2. 先用两三个数手算，再打开 [W01 题解](solutions/w01/README.md) 或在交互指南的 D 课点击“查看题解”。用 `python3 solutions/w01/solution.py` 运行独立的小例子。
3. 用 `python3 labs/check.py 01 --reference` 给参考答案跑同一组公开样例。`python3 labs/check.py all --reference` 可以一次核验 12 周。不会改写作业，也不会自动勾选进度。

## 每周怎么学

| 时间示例 | 核心时间 | 只做这件事 |
|---|---:|---|
| 周二 A | 90 分钟 | 看带时间码的主视频。先写一个预测，画一张形状图或时间线。 |
| 周四 B | 90 分钟 | 看第二组视频。合上视频，回答周指南的问题。英文听不清时用平台提供的字幕，或回到中文补课入口。 |
| 周六 C | 100 分钟 | 先闭卷回想 3 分钟，再做预测、基准和对照。只读和本周观察变量相关的源码，保留原始结果。 |
| 周日 D | 80 分钟 | 独立补一个函数、跑公开测试，再对着结果做 2 分钟复述。 |

每周核心时间 360 分钟，合计 **72 小时**。多出的 1–2 小时用于卡点重听、真实模型或设备挑战。原速视频精确到秒共 **29:32:50**，其余时间主要留给实验和独立作答。讲义和教材按需查一小节。完整观看顺序与时间见[36 个片段](videos.md)。

## 12 周路线

| 周 | 问题与周指南 | 原速视频 | 交付物 | 参考解法 |
|---|---|---:|---|---|
| 01 | [分词与预测](weeks/01.md) | 2:29:40 | 下一词标签和 logits 形状图 | [题解](solutions/w01/README.md) · [代码](solutions/w01/solution.py) |
| 02 | [训练与反向传播](weeks/02.md) | 2:01:20 | 一次过拟合及零学习率对照 | [题解](solutions/w02/README.md) · [代码](solutions/w02/solution.py) |
| 03 | [数据与预训练](weeks/03.md) | 2:29:27 | 可重载权重与参数误差表 | [题解](solutions/w03/README.md) · [代码](solutions/w03/solution.py) |
| 04 | [后训练与 LoRA](weeks/04.md) | 2:35:46 | LoRA 两档 rank 与 rollout 图 | [题解](solutions/w04/README.md) · [代码](solutions/w04/solution.py) |
| 05 | [GPU 与资源估算](weeks/05.md) | 2:26:29 | 内存账本和向量尾块校验 | [题解](solutions/w05/README.md) · [代码](solutions/w05/solution.py) |
| 06 | [算子与编译](weeks/06.md) | 2:22:16 | 分块 attention 误差与 CPU 采样 | [题解](solutions/w06/README.md) · [代码](solutions/w06/solution.py) |
| 07 | [分布式训练](weeks/07.md) | 2:37:12 | 两进程同步与非等分反例 | [题解](solutions/w07/README.md) · [代码](solutions/w07/solution.py) |
| 08 | [并行策略与 MoE](weeks/08.md) | 2:46:32 | 并行策略表与专家负载 | [题解](solutions/w08/README.md) · [代码](solutions/w08/solution.py) |
| 09 | [推理与 KV 缓存](weeks/09.md) | 2:29:58 | 缓存等价性与 GQA 容量 | [题解](solutions/w09/README.md) · [代码](solutions/w09/solution.py) |
| 10 | [推理量化](weeks/10.md) | 2:17:01 | 4/8 位量化误差和存储账本 | [题解](solutions/w10/README.md) · [代码](solutions/w10/solution.py) |
| 11 | [推理引擎与调度](weeks/11.md) | 2:27:07 | 两条调度时间线与共享块图 | [题解](solutions/w11/README.md) · [代码](solutions/w11/solution.py) |
| 12 | [服务压测与排障](weeks/12.md) | 2:30:02 | 原始请求、性能表和一页排障记录 | [题解](solutions/w12/README.md) · [代码](solutions/w12/solution.py) |

## 三道独立验收

- **W04 训练。** 给一个新种子，从随机参数开始，完成去重、训练、验证、断点恢复和答案掩码。能解释为何整串正确率相同也可能没有恢复同一状态。[训练验收](review.md)
- **W08 系统。** 给一组没见过的张量形状，先估字节和 FLOPs，再验证分片重建与两进程梯度。指出需要哪些真机指标才能判断瓶颈。[系统验收](review.md)
- **W12 推理。** 拿 W03 的权重，独立改变输入长度、并发和缓存，先核对输出，再按原始时间戳重算 TTFT、TPOT 与吞吐，给出一个可证伪的排障假设。[结业模板](review.md) · [样例证据](examples/README.md)

每个阶段通过后再向下走。每周只有 6 小时就跳过所有选修。若缺了一周，下次从未完成的实验开始，保留独立作答，不必回放整门课。已经熟悉某一周的内容时，直接做 D 课，通过后再补看答错部分。

## 文件怎么找

| 位置 | 用途 |
|---|---|
| [weeks](weeks/01.md) · [videos.md](videos.md) | 周计划、具体视频、观看区间、课后问题 |
| [labs](labs/README.md) | 可运行的实验、个人作业模板、共用检查命令与选修脚本 |
| [solutions](solutions/README.md) | 每周一个文件夹，与周号对应。每份都有 `README.md` 讲解和能单独执行的 `solution.py` |
| [examples](examples/README.md) | 按周保存的原始 JSON、CSV 与复算条件。可以不重新训练直接读结果 |
| [review.md](review.md) · [结业示范](solutions/capstone.md) | 空白验收模板和可复算的示例报告 |
| [guide](guide/README.md) · [tests](tests/test_solutions.py) | 从 Markdown 与 Python 源文件构建单页指南，验证代码与实验行为 |

## 你需要打开哪些文件

从本页点当周标题即可。想在一个页面内看视频列表、记录进度或带走笔记，双击 [index.html](index.html)，不需要启动服务。代码在 [labs](labs/README.md)，测量记录会写进 `results/`。本包附带的 [examples](examples/README.md) 是出题时的实跑参考，留到第一次独立尝试后再看。

- 想先补 PyTorch 基础，选 [李沐自动求导](https://www.bilibili.com/video/BV1KA411N7Px) 和 [损失函数](https://www.bilibili.com/video/BV1K64y1Q7wu?p=2)。想先从中文讲解入手，可把 [李宏毅解剖大型语言模型](https://www.youtube.com/watch?v=8iFvM7WUUs8) 调到第 1 周第一节。
- 如需补充硬件或论文方向，查[拓展资料](resources.md)。

## 适用范围与核验

这套方案假定你会 Python，能看懂矩阵乘和 HTTP 请求。硬件按 16 GB Apple Silicon Mac 安排。核心练习使用两层、45,024 个参数的教学模型和合成数据，让你可以看清训练、缓存、通信与部署的每一步。[模型源码](labs/tiny.py) · [参数实测](examples/w05/w05-base.json)

想把学到的办法用在真实文本上，第 3 周或第 9 周可以加做 [Pythia-14M 双快照实验](labs/README.md)。仓库不含模型权重。已有缓存时直接运行 `python3 labs/pythia.py`，新环境按需用 `python3 labs/pythia.py --fetch` 获取约 58 MiB 官方文件。[自然语言测试结果](examples/w03/pythia.json)

制作时已在 Mac 上跑通 12 项基准实验，包括双进程 CPU DDP 和本地流式压测。分块、路由、低比特存储及调度里有明确标注的模拟部分。未实测 CUDA、Ascend、生产 vLLM 或多机集群。选修 Qwen 实测了分词与配置，生成分支需要另备本地权重。[实测记录与局限](examples/README.md)

本指南由 AI 根据你的每周时间、学习目标、现有工作区和公开一手资料辅助检索、设计、编写与测试。课程由各自作者发布，周安排和合成练习为本指南设计。链接与版本核对日期为 2026-12-24。[核验方法与资料来源](resources.md)
