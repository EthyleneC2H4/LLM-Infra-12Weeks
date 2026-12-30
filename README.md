# <img src="guide/templates/brand.svg" width="38" height="38" align="absmiddle" alt=""> 从词元到集群 · Token to Cluster

**大模型系统实作指南** · 12 周 · 每周 6–8 小时 · 48 个课次 · 中英文视频 · CPU 核心实验

从预测下一枚词元（token）开始，训练一个小型 Transformer，再把同一份权重接入流式推理服务。沿途用双进程实验和分片模拟理解集群如何分工。上下文变长、请求变多时，**用户要等多久，时间花在哪一步？** 最后一周用实测数据回答这个问题。

**[在线学习](https://ethylenec2h4.github.io/token-to-cluster/)** · [下载离线包](https://github.com/EthyleneC2H4/token-to-cluster/archive/refs/heads/main.zip) · [第 1 周](weeks/01.md) · [课程与教材](resources.md) · [视频课表](videos.md) · [实验手册](labs/README.md) · [题解](solutions/README.md) · [复盘](review.md)

**[昇腾训推实战 · 7 个排障任务](Ascend.md)**　按[推理性能、训练与后训练、算子与通信、模型适配](https://ethylenec2h4.github.io/token-to-cluster/#ascend)选一条路线。先[对齐第一步](Ascend.md#align)，再用 Qwen 与 EvalScope 拆解[排队时间](Ascend.md#measure)，或用两个进程检查[梯度与等待](Ascend.md#train)。七题均有标准库回放，真机复验单列。每项可替换当周一小时选修。[路线预览](guide/ascend-preview.png)

**[随堂图解与代码 · 12 个小实验](notebooks/README.md)**　从[输入与标签](https://ethylenec2h4.github.io/token-to-cluster/#w01-figure-2)、[分块 Softmax](https://ethylenec2h4.github.io/token-to-cluster/#w06-figure-3)或[最后一枚输出](https://ethylenec2h4.github.io/token-to-cluster/#w09-figure-3)试起。切换条件，跟着图读数，再核对 Python 输出和课程源码。每例附一份可运行的 Jupyter 笔记本，以及[《动手学深度学习》](https://zh.d2l.ai/)对应小节。可以替换一次课内手算。[在线目录](https://ethylenec2h4.github.io/token-to-cluster/#figures) · [图解预览](guide/reading-preview.png)

**[Qwen 小模型实战 · 4 周](Qwen.md)**　用同一个 Qwen2.5-0.5B-Instruct 从本机推理、HTTP 部署和 KV 复用，做到继续训练、LoRA 监督微调、在线 RLOO 与选做的 DPO。先做[第一条工单](Qwen.md#start)，再按[五组实测](Qwen.md#board)检查模型究竟改对了什么。每周 6–8 小时，主线第 4 周后可插入。普通练习可用 CPU，[租卡](Qwen.md#cloud)是选项。[交互对照页预览](guide/qwen-preview.png)

**[DeepInfer 专题 · 从第一条请求开始](DeepInfer.md)**　跟着 9 个中文视频片段读源码，每段都有暂停画面、源码行号、一道预测和对应练习。用 [20 组命令输出](examples/deepinfer/walkthrough.json)核对专家搬运、缓存、低精度、调度和性能指标。五节课用 Python 标准库就能练，按第 8–12 周的第 8 小时安排。核心 48 课不变。[专题页面预览](guide/deepinfer-preview.png)

**[前沿系统精读 · 6 讲](Frontier.md)**　每讲 20 分钟，读一张论文原图，先猜结果，再切换三组条件，沿关键代码复算。可替换本周进阶练习。先从[专家通信](Frontier.md#moe)找出计算单元空等的 5 毫秒，或从[检索复用](Frontier.md#rag)看看为什么重排后依然没命中。[交互算例预览](guide/frontier-preview.png)

**[知识标签 · 84 张图解](topics.md)**　按 10 个领域复习。先看[缓存位置](guide/figures/concepts/kv.svg)、[流水线](guide/figures/concepts/pp.svg)或[P95 请求对照](guide/figures/concepts/p95.svg)。交互版先给线索，点“看图核对要点”再揭示关键步骤。可放大、查看原始记录或加入待复习。[预览知识卡](guide/knowledge-preview.png)

## 选择入口

- **打开交互版**　直接[在线阅读](https://ethylenec2h4.github.io/token-to-cluster/)，或下载解压、克隆后双击根目录的 [`index.html`](index.html)，选择“开始第一课”。阅读、作答和查看内置样例不需要启动服务器。
- **直接在 GitHub 阅读**　从[分词与预测](weeks/01.md)开始，或按阶段进入[后训练](weeks/04.md)、[系统资源估算](weeks/05.md)、[推理和 KV 缓存](weeks/09.md)及[服务压测](weeks/12.md)。
- **动手跑实验**　按照[环境说明](labs/README.md)准备 Python 和 PyTorch。先写预测，再对照[实测样例](examples/README.md)检查假设。

```bash
git clone https://github.com/EthyleneC2H4/token-to-cluster.git
cd token-to-cluster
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
2. 先用两三个数手算，再打开 [W01 题解](solutions/w01/README.md) 或在交互指南的 D 课点击“查看解题思路”。用 `python3 solutions/w01/solution.py` 运行独立的小例子。
3. 用 `python3 labs/check.py 01 --reference` 给参考答案跑同一组公开样例。`python3 labs/check.py all --reference` 可以一次核验 12 周。不会改写作业，也不会自动勾选进度。

## 每周怎么学

先在首页选 6、7 或 8 小时，也可进周页面单独调整。每周各自记住选择，切换时保留之前的回答。第 1 周前 45 分钟已经计入 A 课。

- **6 小时 · 核心路径**　完成 A 到 D。每节视频课都给暂停、回想和复述合计保留至少 12 分钟。长片可以从“记录停点”处分两次看。做片段题时留下的回答可以直接用于课尾复述。
- **7 小时 · 多做一次独立实验**　多出的 60 分钟用来换个条件重做。先花 10 分钟写预测，30 分钟自己设计和验证，再用 20 分钟解释结果。命令和样例默认折叠。先试[第 1 周变式](weeks/01.md#有余力再做)。
- **8 小时 · 再追一个问题**　只挑一项进阶资源，最多看 35 分钟。用 15 分钟整理一张图或一小段记录，最后 10 分钟合上资料复述。设备或环境不合适时，回看本周片段即可。

**忙了一周怎么接上？**　先从首页回到未完成的核心课。若实验跑不通，先用随附样例练习读表，保留实验待办，等自己跑通再勾选。加练可以跳过，四节课和三次阶段验收的标准不随预算变化。

| 建议时段 | 核心时间 | 做到哪一步可以停 |
|---|---:|---|
| 周二 A | 80–100 分钟 | 用片段里的例子画出输入和输出。第 2 周起，看片前先用 3 分钟回想一项旧知识。 |
| 周四 B | 70–100 分钟 | 看第二组片段并复述。第 1 周把回想放在 B 课。答不上来时点对应的回看链接。 |
| 周六 C | 85–120 分钟 | 先预测，再跑基准和对照。留下原始文件、对照数字和一个可能的解释。 |
| 周日 D | 80–95 分钟 | 独立写完函数，跑过自测并解释一个边界。第 4、8、12 周在课内完成阶段验收。 |

每周恰好 360 分钟。12 周的核心课共 **72 小时**，其中原速视频 **29:32:50**。每周都选 7 小时共 84 小时，都选 8 小时共 96 小时。看不完的进阶视频可以留到以后，完整的原片区间见[视频课表](videos.md)。

## 12 周路线

| 周 | 问题与周指南 | 原速视频 | 交付物 | 参考解法 | A / B / C / D 分钟 | 第 7 小时实验 |
|---|---|---:|---|---|---|---|
| 01 | [分词与预测](weeks/01.md) | 2:29:40 | 下一词标签和 logits 形状图 | [题解](solutions/w01/README.md) · [代码](solutions/w01/solution.py) | 90 / 95 / 95 / 80 | [重复的 0 能不能删](weeks/01.md#有余力再做) |
| 02 | [训练与反向传播](weeks/02.md) | 2:01:20 | 一次过拟合及零学习率对照 | [题解](solutions/w02/README.md) · [代码](solutions/w02/solution.py) | 80 / 70 / 120 / 90 | [让学习率小十倍](weeks/02.md#有余力再做) |
| 03 | [数据与预训练](weeks/03.md) | 2:29:27 | 可重载权重与参数误差表 | [题解](solutions/w03/README.md) · [代码](solutions/w03/solution.py) | 100 / 80 / 100 / 80 | [按 token 对齐两条曲线](weeks/03.md#有余力再做) |
| 04 | [后训练与 LoRA](weeks/04.md) | 2:35:46 | LoRA 两档 rank 与 rollout 图 | [题解](solutions/w04/README.md) · [代码](solutions/w04/solution.py) | 95 / 90 / 85 / 90 | [在两个 rank 中间插一点](weeks/04.md#有余力再做) |
| 05 | [GPU 与资源估算](weeks/05.md) | 2:26:29 | 内存账本和向量尾块校验 | [题解](solutions/w05/README.md) · [代码](solutions/w05/solution.py) | 90 / 85 / 105 / 80 | [尾块还剩几项](weeks/05.md#有余力再做) |
| 06 | [算子与编译](weeks/06.md) | 2:22:16 | 分块 attention 误差与 CPU 采样 | [题解](solutions/w06/README.md) · [代码](solutions/w06/solution.py) | 85 / 85 / 105 / 85 | [把一整行当成一块](weeks/06.md#有余力再做) |
| 07 | [分布式训练](weeks/07.md) | 2:37:12 | 两进程同步与非等分反例 | [题解](solutions/w07/README.md) · [代码](solutions/w07/solution.py) | 95 / 90 / 95 / 80 | [只有一个样本的进程](weeks/07.md#有余力再做) |
| 08 | [并行策略与 MoE](weeks/08.md) | 2:46:32 | 并行策略表与专家负载 | [题解](solutions/w08/README.md) · [代码](solutions/w08/solution.py) | 95 / 100 / 85 / 80 | [把隐层切成八份](weeks/08.md#有余力再做) |
| 09 | [推理与 KV 缓存](weeks/09.md) | 2:29:58 | 缓存等价性与 GQA 容量 | [题解](solutions/w09/README.md) · [代码](solutions/w09/solution.py) | 80 / 100 / 100 / 80 | [最后一枚何时写入缓存](weeks/09.md#有余力再做) |
| 10 | [推理量化](weeks/10.md) | 2:17:01 | 4/8 位量化误差和存储账本 | [题解](solutions/w10/README.md) · [代码](solutions/w10/solution.py) | 80 / 85 / 110 / 85 | [第二行变了，第一行为什么也变](weeks/10.md#有余力再做) |
| 11 | [推理引擎与调度](weeks/11.md) | 2:27:07 | 两条调度时间线与共享块图 | [题解](solutions/w11/README.md) · [代码](solutions/w11/solution.py) | 95 / 85 / 100 / 80 | [找到连续批处理打平的情况](weeks/11.md#有余力再做) |
| 12 | [服务压测与排障](weeks/12.md) | 2:30:02 | 原始请求、性能表和一页排障记录 | [题解](solutions/w12/README.md) · [代码](solutions/w12/solution.py) | 95 / 85 / 85 / 95 | [用一次追加实验检验排队假设](weeks/12.md#有余力再做) |

**如果目标是训推系统研发**，保留每周基础任务，重点读 C 课结尾的“昇腾场景”。时间紧时，先交付三件东西。

- W01–04　固定输入、掩码和训练状态，整理一个可定位到首处分歧的[单步复现](Ascend.md#align)。
- W05–08　画出[算子搬运边界](Ascend.md#tile)，用同一批数据核对双进程梯度，标明等待和传输各占多少。
- W09–12　先核对[可复用词元和临界带宽](Ascend.md#reuse)，再按请求重算达标吞吐，写出[一页验收记录](Ascend.md#hardware)。

## 三道独立验收

- **W04 训练。** 给一个新种子，从随机参数开始，完成去重、训练、验证、断点恢复和答案掩码。能解释为何整串正确率相同也可能没有恢复同一状态。[训练验收](review.md#gate1)
- **W08 系统。** 给一组没见过的张量形状，先估字节和 FLOPs，再验证分片重建与两进程梯度。指出需要哪些真机指标才能判断瓶颈。[系统验收](review.md#gate2)
- **W12 推理。** 拿 W03 的权重，独立改变输入长度、并发和缓存，先核对输出，再按原始时间戳重算 TTFT、TPOT 与吞吐，给出一个可证伪的排障假设。[结业模板](review.md#report) · [样例证据](examples/README.md)

每个阶段通过后再向下走。每周只有 6 小时就跳过所有选修。若缺了一周，下次从未完成的实验开始，保留独立作答，不必回放整门课。已经熟悉某一周的内容时，直接做 D 课，通过后再补看答错部分。

## 文件怎么找

| 位置 | 用途 |
|---|---|
| [weeks](weeks/01.md) · [videos.md](videos.md) | 周计划、具体视频、观看区间、课后问题 |
| [Qwen](Qwen.md) · [DeepInfer](DeepInfer.md) · [前沿系统精读](Frontier.md) | 小模型实作、推理框架源码、论文与架构图。各专题独立记录进度 |
| [昇腾实战](Ascend.md) · [复算代码](labs/ascend.py) · [证据](examples/ascend/cases.json) | 七个场景、单步与双进程检查、Qwen 复用和随附压测摘要 |
| [notebooks](notebooks/README.md) | 每周一份独立的 Python 笔记本，含小例子、对照输出、追问与解答 |
| [labs](labs/README.md) | 可运行的实验、个人作业模板、共用检查命令与选修脚本 |
| [solutions](solutions/README.md) | 每周一个文件夹，与周号对应。每份都有 `README.md` 讲解和能单独执行的 `solution.py` |
| [examples](examples/README.md) | 按周保存的原始 JSON、CSV 与复算条件。可以不重新训练直接读结果 |
| [review.md](review.md) · [结业示范](solutions/capstone.md) | 空白验收模板和可复算的示例报告 |
| [guide](guide/README.md) · [tests](tests/test_solutions.py) | 从 Markdown 与 Python 源文件构建单页指南，验证代码与实验行为 |

## 你需要打开哪些文件

从本页点当周标题即可。想在一个页面内看视频列表、记录进度或带走笔记，双击 [index.html](index.html)，不需要启动服务。代码在 [labs](labs/README.md)，测量记录会写进 `results/`。本包附带的 [examples](examples/README.md) 是出题时的实跑参考，留到第一次独立尝试后再看。

- 想先补 PyTorch 基础，选 [李沐自动求导](https://www.bilibili.com/video/BV1KA411N7Px) 和 [损失函数](https://www.bilibili.com/video/BV1K64y1Q7wu?p=2)。想先从中文讲解入手，可把 [李宏毅解剖大型语言模型](https://www.youtube.com/watch?v=8iFvM7WUUs8) 调到第 1 周第一节。
- 想读论文，从[系统总图](Frontier.md)选一讲。找课程、教材和其他项目可查[拓展资料](resources.md)。

## 适用范围与核验

这套方案假定你会 Python，能看懂矩阵乘和 HTTP 请求。硬件按 16 GB Apple Silicon Mac 安排。核心练习使用两层、45,024 个参数的教学模型和合成数据，让你可以看清训练、缓存、通信与部署的每一步。[模型源码](labs/tiny.py) · [参数实测](examples/w05/w05-base.json)

想把学到的办法用在真实文本上，第 3 周或第 9 周可以加做 [Pythia-14M 双快照实验](labs/README.md)。仓库不含模型权重。已有缓存时直接运行 `python3 labs/pythia.py`，新环境按需用 `python3 labs/pythia.py --fetch` 获取约 58 MiB 官方文件。[自然语言测试结果](examples/w03/pythia.json)

制作时已在 Mac 上跑通 12 项基准实验，包括双进程 CPU DDP 和本地流式压测。分块、路由、低比特存储及调度里有明确标注的模拟部分。未实测 CUDA、Ascend、生产 vLLM 或多机集群。[Qwen 实战](Qwen.md)已用完整 0.5B 权重在 CPU 上实测，样例仅代表这组教学任务。权重由学习者在本地单独准备。[实测记录与局限](examples/README.md)

本指南由 AI 根据你的每周时间、学习目标、现有工作区和公开一手资料辅助检索、设计、编写与测试。课程由各自作者发布，周安排和合成练习为本指南设计。主课资料核对于 2026-12-24，前沿系统精读核对于 2026-12-29。[核验方法与资料来源](resources.md)
