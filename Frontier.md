# 前沿系统精读

[学习总览](README.md) · [知识标签](topics.md) · [六个实验](labs/frontier.py)

沿着模型从训练到上线的路径，读六篇 2026 年会议论文。每讲看图 3 分钟，读实验数据 5 分钟，换条件、追源码 9 分钟，最后用 3 分钟写下判断。

![六讲在系统中的位置。编号是学习顺序，箭头是数据流向](guide/figures/frontier/map.svg)

[01 注意力算子](#fa4) · [02 参数分片](#fsdp) · [03 专家通信](#moe) · [04 强化学习采样](#roll) · [05 检索复用](#rag) · [06 分离部署](#pd)

**每讲 20 分钟**　按编号学习，箭头表示数据流向。也可以从对应周次选读一讲。补课视频按需回看。

GitHub 的配图展示原理和第二组算例。克隆后用浏览器打开[交互版](index.html#frontier)可切换三组条件。终端命令从学习包根目录运行，去掉 `--case` 和编号可看全部三组。教学数字来自标准库模拟，论文实测另列。

<a name="fa4"></a>

## 01 · 矩阵乘更快，为什么还要改 softmax？

**[GPU 与算子](topics.md#gpu)**　[FlashAttention](topics.md#flash) · [在线 softmax](topics.md#softmax) · [性能剖析](topics.md#profile)

[FlashAttention-4 · MLSys 2026](https://mlsys.org/2026/papers/0c877a5e-b3eb-51cf-8893-ed41748ecc9d) · [补课视频 · 在线 softmax 12:36 起](https://www.youtube.com/watch?v=lw8dYsg-a7E&t=756s)

查询 Q 和键 K 决定分数，值 V 提供要加权的内容。为防指数过大，先从每个分数里减去同一个基准。新块的最高分只高一点时，FA4 可以沿用旧基准，少改写一次旧累加值。

![FA4 把旧值缩放后与新贡献相加。阈值为 8 时保留基准 2，新项概率仍为 16/19](guide/figures/frontier/fa4.svg)

**读图**　[原图 1 · PDF 第 5 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=5)　只看右图第一个计算单元 SM 0。沿同一查询块找到分数 S、权重 P 和新贡献 PV。再看教学图的加号，旧值怎样与 PV 合并？

<details>
<summary>读论文 · 图 1 讲分工，哪组数据能检验缩放？</summary>

Zadouri 等，*FlashAttention-4: Algorithm and Kernel Pipelining Co-Design for Asymmetric Hardware Scaling*。

Blackwell GPU 的矩阵乘提速更快，指数和缩放更容易成为瓶颈。图 1 展示线程分工，跳过缩放的判据见[第 3.1.4 节](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=7)。对照[左下表 5 和右下表 11 的末行](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=14)，[表 11 的标题在次页](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=15)。B200、非因果、长度 32,768、批量 1、16 头、头维 128 下，始终缩放用 6.829 ms，默认用 5.625 ms，前向内核用时约少 17.6%。

**工程落点 · 开源算子**　[PyTorch FlexAttention](https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/) 提供 FA4 后端。单测时先确认内核，把首次编译单独计时。服务首字延迟还含排队等环节。[第一作者 Ted Zadouri 报告](https://www.youtube.com/watch?v=kPKKvBqQoFI)

</details>

**先猜**　这里用 2 的幂。旧分数 2、1 减去基准 2，权重为 1、1/2，旧分母就是 3/2。新分数为 5 时，把阈值从 0 调到 8，沿用旧基准，新项的概率会怎样变？

<details>
<summary>读 FA4 源码 · 为什么上游写 ≥，本地却写 >？</summary>

先看 [SM100 的阈值开关](https://github.com/Dao-AILab/flash-attention/blob/928cdea0aaa96ea99a366109cc64d4207a69b84d/flash_attn/cute/flash_fwd_sm100.py#L2961-L2969)。这个分支对 16 位 V 取 8，其他位宽取 0。再看 [update_row_max_from_local](https://github.com/Dao-AILab/flash-attention/blob/928cdea0aaa96ea99a366109cc64d4207a69b84d/flash_attn/cute/softmax.py#L344-L363) 的 `acc_scale_`，它用旧减新。若它大于等于负阈值，就保留旧基准。练习用新减旧，只有 `score - old > threshold` 才换基准，等于 8 仍保留。

[本地 rescale](labs/frontier.py#L12) · [对照三组记录](examples/frontier/cases.json#L2)

**按条件核对**　[阈值 0](examples/frontier/cases.json#L11) · [阈值 8](examples/frontier/cases.json#L21) · [新分数 11](examples/frontier/cases.json#L31)

```bash
python3 labs/frontier.py fa4 --case 2
```

**核对**　[第 6 周](weeks/06.md)用自然指数。若原始分数是 x，先算 `s = x / ln(2)`，则 `exp(x) = 2**s`。本题给的是 s。基准为 5 时权重为 1/8、1/16、1，基准为 2 时为 1、1/2、8。新项除以总和，两次都是 16/19。新分数为 11 时，差值 9 越过阈值，旧值乘 1/512。这里只算一行，未模拟低精度舍入。

</details>

**带走一问**　如果换了精度或注意力掩码，先重测什么？

<details>
<summary>核对思路</summary>

给两种实现相同的输入和掩码，先和高精度结果比较最大绝对误差，检查有无溢出。热身后再单测前向耗时。要判断用户体验，还要独立测首字延迟。

</details>

[回到第 6 周](weeks/06.md)

<a name="fsdp"></a>

## 02 · 每张卡分得一样多，为什么还要搬数据？

**[并行与通信](topics.md#parallel)**　[FSDP](topics.md#fsdp) · [集合通信](topics.md#collective) · [显存估算](topics.md#memory)

[veScale-FSDP · MLSys 2026](https://mlsys.org/2026/papers/0931dd22-134c-5303-914c-2e3a33e8b996) · [补课视频 · 大规模并行](https://www.youtube.com/watch?v=6-cXp-aOmdg)

全分片数据并行（FSDP）把训练状态分给多张卡。把三个张量 A、B、C 想成分别占 6、12、2 格的长条。若 B 必须整块更新，切口穿过块时，就可能要从另一张卡取回缺的部分。

![B 的 12 格可分为三块或两块。块长为 4 时，按 ABC 排列能让两卡各自持有完整块](guide/figures/frontier/fsdp.svg)

**读图**　[原图 6 · PDF 第 6 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=6)　在 (a) 找被设备边界切开的橙色 Block 0，再看 (b) 把填充移到了哪里。本图的 B1 对应这第一个块。练习固定每卡 10 格，只看重排，暂时不加填充。

<details>
<summary>读论文 · 布局规划和减少拷贝各起什么作用？</summary>

Wang 等，*veScale-FSDP: Flexible and High-Performance FSDP at Scale*。

规划器决定参数顺序和填充位置，[图 7 的 DBuffer](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=7) 则让计算和通信共用缓冲区，减少拷贝。[表 2](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=11) 固定 32 张 GPU、GPT-OSS 风格模型和 8 位 Adam，以完整系统吞吐为 100%。只关规划器剩 65.4%，只关 DBuffer 剩 92.8%。这是两次独立对照，不能把降幅相加。

**工程落点 · 生产训练**　作者报告在 [ByteDance Seed 的训练负载](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=2)中使用。[图 11](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=11) 说明保住大块也可能引入额外填充。

</details>

**先猜**　按 ABC 排列，第 10 格后切开。B 的前 4 格在左卡，后 8 格在右卡。把 B 的块长从 4 改成 6，哪个块会被切开？

<details>
<summary>读 veScale 源码 · 谁选布局，谁执行切分？</summary>

先在[算法 1](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=7)找布局规划。公开的 [RaggedShard._split_tensor](https://github.com/volcengine/veScale/blob/d9a2957b94647b0cf1e840fe32ee274d4eb930fc/vescale/dtensor/placement_types.py#L65-L90) 执行已经给出的份额。B 共 12 格，`local_units = [1, 2]` 时每份为 12 ÷ 3 = 4 格，切出 4 和 8 格。练习从切口反推两边各有几格，用余数判断块是否完整。

[本地 shard](labs/frontier.py#L33) · [对照三组记录](examples/frontier/cases.json#L34)

**按条件核对**　[ACB · 块长 4](examples/frontier/cases.json#L45) · [ABC · 块长 4](examples/frontier/cases.json#L57) · [ABC · 块长 6](examples/frontier/cases.json#L69)

```bash
python3 labs/frontier.py fsdp --case 3
```

**核对**　ACB 时，左卡留给 B 的空间为 10 − 6 − 2 = 2 格。换为 ABC 后是 10 − 6 = 4 格。若每块长 6，4 除以 6 余 4，B1 仍缺右卡上的 2 格。`aligned` 只检查 B，不代表所有通信都省掉了。

</details>

**带走一问**　少了一次拷贝，却增加了填充字节，怎么判断值不值得？

<details>
<summary>核对思路</summary>

先看峰值显存能否容纳新的布局，再固定模型、批量和并行配置，比较每步增加的传输字节、减少的拷贝时间和整步吞吐。

</details>

[回到第 7 周](weeks/07.md)

<a name="moe"></a>

## 03 · 专家能不能边收数据边计算？

**[并行与通信](topics.md#parallel)**　[MoE 路由](topics.md#moe) · [专家并行](topics.md#ep) · [通信重叠](topics.md#overlap)

[MegaScale-MoE · EuroSys 2026](https://doi.org/10.1145/3767295.3769325) · [补课视频 · MoE](https://www.youtube.com/watch?v=cKSwj_qZ8Jg)

混合专家模型（MoE）把 token 路由给不同专家。一个计算块可能需要多张卡的输入。MegaScale-MoE 让已就绪的块先算，其他块继续传输。一个块开工要同时满足数据已到齐、计算单元已空闲。

![来自两张卡的 token 分成两个子任务。下方实验把计算拆成三块，演示边传边算如何用 11 ms 完成](guide/figures/frontier/moe.svg)

**读图**　[原图 10c · PDF 第 7 页](https://arxiv.org/pdf/2505.11432#page=7)　在 (c) 沿 A、D 走到 Subtask 0，再沿 F、H 走到 Subtask 1。原图的字母是 token。下面的时间线按整块编号 1、2、3，每块可能含多枚 token。

<details>
<summary>读论文 · 单层省的时间能直接算到整步吗？</summary>

Jin 等，*MegaScale-MoE: Large-Scale Communication-Efficient Training of Mixture-of-Experts Models in Production*。

[图 16c](https://arxiv.org/pdf/2505.11432#page=11) 的每对柱子比较同一层的通信和计算时间，橙色关闭重叠，蓝色开启。图下正文报告，六种模型的整步迭代时间减少 7.1%–12.9%。整步还包含其他层和更新工作，不能把单层柱高的比例当成整步加速比。

**工程落点 · 生产训练**　[生产案例](https://arxiv.org/pdf/2505.11432#page=12)同时用了多项优化。单测重叠时保持路由、并行度、输入和各专家负载一致。

</details>

**先猜**　每块计算 3 ms。三块传输依次用 2、2、9 ms。边传边算时，第二块算完后要等第三块多久？

<details>
<summary>对照 Flux 源码 · 计算块要等哪些信号？</summary>

**同类实现**　ByteDance 的 Flux 可用来核对等待机制。先找[单独发起数据收集的通信流](https://github.com/bytedance/flux/blob/19831ca2d820e3e782ed1d15d8b52d0898b78b26/python/flux/triton/moe_ag_scatter.py#L118-L134)，再看[内核的就绪信号](https://github.com/bytedance/flux/blob/19831ca2d820e3e782ed1d15d8b52d0898b78b26/python/flux_triton/kernels/moe_ag_scatter.py#L150-L171)。`ld_acquire` 等所需来源，随后 `tl.dot` 做乘加。练习把多个信号简化为最后一份输入到齐的时刻 `ready`，用 `free` 表示计算单元空闲的时刻。

[本地 overlap](labs/frontier.py#L54) · [对照三组记录](examples/frontier/cases.json#L72)

**按条件核对**　[全部到齐再算](examples/frontier/cases.json#L91) · [边传边算](examples/frontier/cases.json#L113) · [末块传 9 ms](examples/frontier/cases.json#L135)

```bash
python3 labs/frontier.py moe --case 3
```

**核对**　第三块第 13 ms 到齐，前一块在第 8 ms 算完，中间等 5 ms，总用时 16 ms。同样的慢传输若串行执行需 13 + 9 = 22 ms。第一组的 15 ms 使用了更快的输入，不能据此断言重叠变慢。`idle_ms` 不计第一块开算前的等待。

</details>

**带走一问**　整步仍然慢，怎样区分数据没到和某个专家分到了太多 token？

<details>
<summary>核对思路</summary>

按专家记录 token 数、输入到齐时间和计算起止时间。输入迟到且设备空闲，先查通信。数据齐了却只有一个专家还在算，再查路由偏斜。

</details>

[回到第 8 周](weeks/08.md) · [对照 DeepInfer 的专家权重搬运](DeepInfer.md#08)

<a name="roll"></a>

## 04 · 同步强化学习为什么总在等最后一题？

**[后训练](topics.md#post)**　[在线采样](topics.md#rollout) · [长尾采样](topics.md#tailbatch) · [可验证奖励](topics.md#rlvr)

[RollPacker · NSDI 2026](https://www.usenix.org/conference/nsdi26/presentation/gao-wei) · [作者报告 · USENIX](https://www.youtube.com/watch?v=DzfmJzAzMG0)

同步强化学习用当前模型生成一批回答，再打分、更新。RollPacker 有两层选择。一题可以生成多个候选回答，一轮也可以多发几道题。短轮没赶上的题会进入长题队列，用后续策略重新生成。

![RollPacker 将第 3、5、12 题推迟到长轮。三短一长的等待时间依次为 4、5、6、12](guide/figures/frontier/roll.svg)

**读图**　[原图 3 · PDF 第 5 页](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=5)　图 3 上半是固定批次。下半沿第 3、5、12 题的红叉走到长题队列，再找到第 4 轮。取消一条候选回答和推迟整道题是两件事。练习只模拟整题的去向。

<details>
<summary>读论文 · 为什么图里的 4.81 不能直接当加速倍数？</summary>

Gao 等，*RollPacker: Taming Long-Tail Rollouts for RL Post-Training with Tail Batching*。

先在[图 6](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=6)分清采样、奖励和训练。再看[图 16](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=14)，同为 128 张 GPU 时，两柱的标注共享同一个基准。应算 4.81 ÷ 2.18 ≈ 2.21，不能把 4.81 当作同卡数下的加速比。实验使用 Qwen2.5-14B、16K 长度上限，记录连续 20 步平均样本吞吐。完整系统还优化了奖励调度和训练流水。

**工程落点 · 研究原型**　对照[图 9 的验证曲线](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=11)时，另查长题正确率和每道题保留的候选数。全题覆盖并不足以排除对短回答的偏好。

</details>

**先猜**　固定批次共用 37 个时间单位，三短一长用 27 个。如果取消和资源争用额外占 12 个时间单位，哪种安排更快？

<details>
<summary>读 RollPacker 源码 · 取消回答和推迟题目有何区别？</summary>

在[公开调度器的范围说明](https://github.com/Farrrrland/RollPacker/blob/1dc8aae739ec4e5651929bd0c9c225b41dcb30f1/roll/distributed/scheduler/generate_scheduler.py#L587-L604)确认版本限制。[`response_count` 和 `abort_requests`](https://github.com/Farrrrland/RollPacker/blob/1dc8aae739ec4e5651929bd0c9c225b41dcb30f1/roll/distributed/scheduler/generate_scheduler.py#L759-L780) 展示的是某一题收够候选后的取消。练习的 `deferred.append` 对应图 3 中另一层操作，把没赶上短轮的整道题排入长轮。公开片段不足以验证完整调度器。

[本地 tail_batches](labs/frontier.py#L84) · [对照三组记录](examples/frontier/cases.json#L140)

**按条件核对**　[每轮固定 3 题](examples/frontier/cases.json#L187) · [三短一长](examples/frontier/cases.json#L239) · [再加开销 12](examples/frontier/cases.json#L291)

```bash
python3 labs/frontier.py roll --case 3
```

**核对**　前四题的模拟耗时为 2、3、12、4。第一个短轮到第 4 个时间单位就收齐了第 1、2、4 题，第 3 题推迟。后两轮推迟第 5、12 题。`accepted` 里短轮按完成顺序列出题号，展开四轮可见 1–12 各一次。长轮重跑已计入 27，额外的 12 只计新增成本。

</details>

**带走一问**　只留最快的候选，即便每题都训练过，答案长度分布还可能怎样变？

<details>
<summary>核对思路</summary>

短回答可能更容易入选。固定同一批题，对照筛选前后的回答长度和正确率，再按题目难度分组，检查长题有没有受损。

</details>

[回到第 4 周](weeks/04.md) · [对照 Qwen 的在线更新](Qwen.md#4)

<a name="rag"></a>

## 05 · 文档都见过，为什么缓存没命中？

**[推理与缓存](topics.md#inference)**　[检索增强生成](topics.md#rag) · [前缀缓存](topics.md#prefix) · [模型评测](topics.md#eval)

[ContextPilot · MLSys 2026](https://mlsys.org/2026/papers/7e9c09d9-22d9-51d1-8513-a086c35eb31d) · [补课视频 · 共享 KV](https://www.youtube.com/watch?v=Mv8CDV4jpJM)

检索增强生成（RAG）把检索到的文档放入提示。缓存复用要从开头连续匹配。ContextPilot 找出可对齐的上下文，重排文档，再用额外的说明告诉模型原先的相关性排名。

![ContextPilot 将检索顺序和实际输入顺序分开，让共同前缀可复用](guide/figures/frontier/rag.svg)

**读图**　[原图 5 · PDF 第 8 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=8)　跟着图 5 中的 C6 看。把文档 1、2、3、4 分别叫 A、B、C、D。历史 C1 是 ABC，新请求 C6 从 2、1、4 变为 1、2、4，即 BAD 变成 ABD。检索排名仍是 B 优先。

<details>
<summary>读论文 · 少算了 token，回答质量也会提高吗？</summary>

Jiang 等，*ContextPilot: Fast Long-Context Inference via Context Reuse*。

在[图 3](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=5)区分索引与推理引擎。[多会话实验](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=9)在 H100 上用 Qwen3-4B-Instruct-2507，检索前 15 个片段，事先建好索引。对照[表 2 的 QASPER 第一行](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=10)，相较 Radix Cache，预填充吞吐约为原来的 1.41 倍（46,619.9 ÷ 33,034.6）。衡量回答与参考答案重合程度的 F1 从 27.9% 降至 26.8%，低 1.1 个百分点。

**工程落点 · 开源框架对照**　[vLLM 自动前缀缓存](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/)可复用相同前缀。文档重排是额外步骤。实验只计算待处理的 token 数，无法据此推出 F1 或服务延迟。

</details>

**先猜**　A、B、D 分别有 1,200、800、500 枚 token。对齐成 ABD 后另加 20 枚排名说明。若系统提示又换了，只数文档和排名说明，还要算多少枚？

<details>
<summary>读 ContextPilot 源码 · 为什么排出 ABD 还不能保证命中？</summary>

从[父节点前缀](https://github.com/EfficientContext/ContextPilot/blob/76b9dcd3cb15602a10dafc1ce0b155d363a378f3/contextpilot/context_ordering/intra_ordering.py#L160-L189)读起。`parent_docs` 相当于实验里的 `candidate`，把 AB 放前面，再追加剩余的 D。继续追[从根到叶收集文档](https://github.com/EfficientContext/ContextPilot/blob/76b9dcd3cb15602a10dafc1ce0b155d363a378f3/contextpilot/context_ordering/intra_ordering.py#L211-L244)。实际命中还得看引擎，练习从第一个不相同的文档起停止计数。

[本地 reuse](labs/frontier.py#L112) · [对照三组记录](examples/frontier/cases.json#L294)

**按条件核对**　[按排名拼接](examples/frontier/cases.json#L303) · [对齐前缀](examples/frontier/cases.json#L313) · [再换系统提示](examples/frontier/cases.json#L323)

```bash
python3 labs/frontier.py rag --case 3
```

**核对**　假定模型、权限、分词和分块兼容，文档边界恰好对齐。系统提示相同且 AB 在缓存中，待算 500 + 20 = 520 枚。若开头改变，文档部分命中 0 枚，待算 2,500 + 20 = 2,520 枚。排名提示放在共享部分之后。

</details>

**带走一问**　如果两份材料互相矛盾，如何验证重排没有改变模型采用的证据？

<details>
<summary>核对思路</summary>

准备答案已知、来源有新旧冲突的题。只交换文档位置，检查回答、引用来源和 F1，再看预填充开销。若优先级被颠倒，保留原序。

</details>

[回到第 11 周](weeks/11.md) · [对照 DeepInfer 的缓存口径](DeepInfer.md#09)

<a name="pd"></a>

## 06 · 预填充和解码拆开，卡应该怎么分？

**[部署与服务](topics.md#serving)**　[预填充与解码分离](topics.md#split) · [吞吐量](topics.md#throughput) · [TTFT](topics.md#ttft)

[Beyond the Buzz · MLSys 2026](https://mlsys.org/2026/papers/7ed65244-e025-5eb4-9371-c70de15a2664) · [补课视频 · 分离部署](https://www.youtube.com/watch?v=XiALpGgNC20)

预填充池 P 读入提示，解码池 D 逐步生成回答。两池之间要传键值缓存（KV）。每条请求都经过这三段，因此整体处理能力受最慢的一段限制。

![预填充和解码通过 KV 链路交接。六张预填充卡配两张解码卡，链路充足时上限为每秒 12 条](guide/figures/frontier/pd.svg)

**读图**　[原图 3 · PDF 第 5 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=5)　把图 3 的 Context Server 看作 P，Generation Server 看作 D。图中用实例数乘每个实例的处理速率。练习假设每个实例用一张卡，并单独列出中间链路的容量。

<details>
<summary>读论文 · 换一根对照柱，为什么倍数不同？</summary>

Mitra 等。会议题名是 *Beyond the Buzz: A Pragmatic Take on Inference Disaggregation*，PDF 首页题为 *A Pragmatic Exploration of Prefill-Decode Disaggregation in Large Scale Inference*。

[图 8](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=7)说明输入和输出长度会改变拆分收益。[图 12 左图](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=8) 的 Goodput 只统计满足延迟目标的请求。H200、DeepSeek-R1-Distill-Llama-8B，输入 3K、输出 300，到达率 5–45 条/秒，首个 token 与后续间隔目标分别为 200 ms 和 10 ms。

**动手复算**　把蓝色动态方案的柱顶数值除以同一张子图的静态方案。左图数每秒达标的请求，右图折算到每张卡。

| 看哪两根柱 | 动态 ÷ 静态 | 按图复算 |
|---|---|---|
| 左图，和 3∶1 配比比较 | 18.64 ÷ 2.26 | 约 8.25 倍 |
| 左图，和最佳静态配置比较（P、D 各两个单卡实例） | 18.64 ÷ 12.27 | 约 1.52 倍 |
| 右图，和同一最佳静态配置比较 | 3.96 ÷ 3.07 | 约 1.29 倍 |

**读图提醒**　同页正文把后两项都概括为 2 倍，与柱顶数字无法直接对上。这里保留两种读法，差异原因未确认。图中各组都已拆分，不能据此断言拆分优于合部署。

**工程落点 · 服务框架**　[NVIDIA Dynamo 的分离部署](https://docs.nvidia.com/dynamo/knowledge-base/concepts/system-architecture/disaggregated-serving)说明两池如何交接。要判断是否拆分，需在相同卡数、请求轨迹和延迟门槛下和合部署比较。

</details>

**先猜**　总共 8 张卡，P 每卡每秒处理 2 条，D 每卡每秒处理 6 条。已经分成 6 张 P 和 2 张 D，若 KV 链路只能传 8 条/秒，整体上限是多少？

<details>
<summary>读 Dynamo 源码 · 从请求量推算卡数要先知道什么？</summary>

[Dynamo Planner](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L175-L187) 从需求反推副本数。[预填充侧](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L448-L471)用 `ttft_sla_ms` 限制首个 token 延迟，[解码侧](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L512-L531)用 `itl_sla_ms` 限制后续 token 间隔。练习反过来固定卡数，用 `min` 算稳态上限。固定提交中的实现与论文实验版本可能不同。

[本地 capacity](labs/frontier.py#L138) · [对照三组记录](examples/frontier/cases.json#L326)

**按条件核对**　[P 4 ＋ D 4](examples/frontier/cases.json#L334) · [P 6 ＋ D 2](examples/frontier/cases.json#L343) · [链路限 8 条/秒](examples/frontier/cases.json#L352)

```bash
python3 labs/frontier.py pd --case 3
```

**核对**　链路能传 24 条/秒时，4+4 的上限是 min(8, 24, 24) = 8，6+2 是 min(12, 12, 24) = 12。把链路限制改成 8，瓶颈转到 KV 传输。上限未计入排队、冷启动和突发流量，无法保证请求按时完成。

</details>

**带走一问**　两种分法的上限都可能是每秒 8 条。怎样判断该加预填充卡，还是先查 KV 传输？

<details>
<summary>核对思路</summary>

先分别记录预填充入口队列、等待传输的 KV 队列和解码空闲时间。若 KV 积压、解码等输入且传输已满，再增加预填充卡也无法突破链路上限。

</details>

[回到第 12 周](weeks/12.md) · [对照逐请求验收](DeepInfer.md#12)

---

AI 辅助编写。2026-12-29 对照会议论文和固定版本的公开实现复核。配图按机制重绘，补课视频用于回顾先修知识，作者报告单独标注。
