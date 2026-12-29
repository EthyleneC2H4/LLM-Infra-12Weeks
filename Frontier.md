# 前沿系统精读

[学习总览](README.md) · [知识标签](topics.md) · [本地实验](labs/frontier.py)

从训练集群到在线服务，选读六篇 2026 年会议论文。每讲 20 分钟，沿图看数据怎么走，核对一组实测，再用代码和算例判断优化何时有用。

![训练、后训练和在线服务的六个观察点](guide/figures/frontier/map.svg)

[01 注意力算子](#fa4) · [02 参数分片](#fsdp) · [03 专家通信](#moe) · [04 强化学习采样](#roll) · [05 检索增强生成](#rag) · [06 分离部署](#pd)

也可从第 4、6、7、8、11、12 周的进阶时段进入。先看图 3 分钟，读论文图表 5 分钟，追代码和做实验 9 分钟，最后用 3 分钟写下你的判断。视频按需回看，练习只用 Python 标准库。

<a name="fa4"></a>

## 01 · 矩阵乘更快，为什么还要改 softmax？

**[GPU 与算子](topics.md#gpu)**　[FlashAttention](topics.md#flash) · [在线 softmax](topics.md#softmax) · [性能剖析](topics.md#profile)

[FlashAttention-4 · MLSys 2026](https://mlsys.org/2026/papers/0c877a5e-b3eb-51cf-8893-ed41748ecc9d) · [原图 1 · PDF 第 5 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=5) · [补课视频 · 在线 softmax](https://www.youtube.com/watch?v=lw8dYsg-a7E&t=756s)

Blackwell 上，矩阵乘和指数运算的吞吐增长不同步。FlashAttention-4 让不同线程组分担矩阵乘、softmax 和缩放。分块计算时，通常用当前最大分数作基准。新块分数略高时，先沿用旧基准就能少改写一次累加值。

![FA4 的计算分工和条件缩放](guide/figures/frontier/fa4.svg)

**先猜**　第一块分数为 2 和 1，新块分数为 5。切到「阈值 8」，基准和概率会一起变吗？

<details>
<summary>读论文 · 只改缩放策略，前向耗时差多少？</summary>

Zadouri 等，*FlashAttention-4: Algorithm and Kernel Pipelining Co-Design for Asymmetric Hardware Scaling*。先在图 1 追同一个查询块，再读 [第 3.1.4 节的缩放条件](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=7)。对照[附录表 5 和表 11 的最后一行](https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf#page=14)。B200 上，非因果、序列长 32,768、批量 1、16 个头、头维 128 时，每次都缩放用 6.829 ms，默认内核用 5.625 ms。这里计的是前向内核，不能直接换算成用户首字延迟。

**工程落点 · 开源算子**　[PyTorch FlexAttention](https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/) 已提供 FA4 后端。检查实际调用的内核，把首次编译与稳态计时分开。想听设计过程，可看 [Ted Zadouri 的 GPU MODE 报告](https://www.youtube.com/watch?v=kPKKvBqQoFI)。

</details>

<details>
<summary>读代码 · 追踪基准和分母</summary>

沿 [SM100 阈值开关](https://github.com/Dao-AILab/flash-attention/blob/928cdea0aaa96ea99a366109cc64d4207a69b84d/flash_attn/cute/flash_fwd_sm100.py#L2961-L2969) 找到 [update_row_max_from_local](https://github.com/Dao-AILab/flash-attention/blob/928cdea0aaa96ea99a366109cc64d4207a69b84d/flash_attn/cute/softmax.py#L344-L363)。这个实现对 16 位 V 取阈值 8，其他位宽走 0。比较发生在以 2 为底的指数坐标里。

[本地 rescale](labs/frontier.py#L12) · [核对三组输出](examples/frontier/cases.json#L2)

```bash
python3 labs/frontier.py fa4
```

用纸笔核对，按基准 2 计算时权重是 1、1/2、8，按基准 5 计算时是 1/8、1/16、1。两次新项的概率都是 16/19。把 5 换成 11，差值 9 越过阈值。这一行算例没有模拟线程组协同和低精度舍入。

</details>

**带走一问**　如果换了精度或注意力掩码，应该先重测哪项误差和哪段时间？

<details>
<summary>核对思路</summary>

固定输入和掩码，先与高精度结果比较输出最大绝对误差，确认没有溢出。热身后再单测前向内核时间。若关注用户等待，还要独立测端到端首字延迟。

</details>

[回到第 6 周](weeks/06.md)

<a name="fsdp"></a>

## 02 · 每张卡分得一样多，为什么还要搬数据？

**[并行与通信](topics.md#parallel)**　[FSDP](topics.md#fsdp) · [集合通信](topics.md#collective) · [显存估算](topics.md#memory)

[veScale-FSDP · MLSys 2026](https://mlsys.org/2026/papers/0931dd22-134c-5303-914c-2e3a33e8b996) · [原图 6 · PDF 第 6 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=6) · [补课视频 · 大规模并行](https://www.youtube.com/watch?v=6-cXp-aOmdg)

优化器有时要一起读取整块参数。按元素平分，切口可能穿过块中间。veScale 允许同一张量分给各卡的份额不同，再通过重排和张量之间的填充，兼顾完整块、连续存放和通信缓冲区等长。

![相同的两张卡，各分十格。重排让 B 的块边界对齐卡间切口](guide/figures/frontier/fsdp.svg)

**先猜**　切口固定在第 10 格后。按 ABC 排列时，B 左边 4 格、右边 8 格。若改成每 6 格一块，还能免去跨卡拼接吗？

<details>
<summary>读论文 · 怎样分清布局规划和通信缓冲区的贡献？</summary>

Wang 等，*veScale-FSDP: Flexible and High-Performance FSDP at Scale*。图 6 关注切口，[图 7](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=7) 关注避免额外复制的 DBuffer。[表 2](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=11) 在 32 张 GPU、GPT-OSS 风格模型和 8 位 Adam 下，把完整系统吞吐归一化为 100%。单独关闭规划器剩 65.4%，单独关闭 DBuffer 剩 92.8%。两个降幅不能相加。

**工程落点 · 生产训练**　作者报告在 [ByteDance Seed 的训练负载](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=2)中部署。再看[图 11](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=11)，大块配置可能付出明显的填充成本。

</details>

<details>
<summary>读代码 · 谁决定每张卡切走多少元素？</summary>

[veScale 的 _split_tensor](https://github.com/volcengine/veScale/blob/d9a2957b94647b0cf1e840fe32ee274d4eb930fc/vescale/dtensor/placement_types.py#L65-L90) 依照 `local_units` 和总元素数切连续视图。B 分成 4、8 格时，可填相对份额 1、2。这里执行已给定的布局，完整规划过程另见[算法 1](https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf#page=7)。

[本地 shard](labs/frontier.py#L30) · [核对三组输出](examples/frontier/cases.json#L28)

```bash
python3 labs/frontier.py fsdp
```

实验只检查 B 的块边界。最后把块长改成 6，原先可用的布局又会失效。真实训练还要考虑多个参数组和通信对齐。

</details>

**带走一问**　某个切分方案少了一次拷贝，却增加了填充字节，应当怎样判断值不值得？

<details>
<summary>核对思路</summary>

记录每步多传的填充字节和省掉的拷贝时间。用同一模型、批量和并行设置比较峰值显存与整步吞吐，先确认装得下，再看是否更快。

</details>

[回到第 7 周](weeks/07.md)

<a name="moe"></a>

## 03 · 专家能不能边收数据边计算？

**[并行与通信](topics.md#parallel)**　[MoE 路由](topics.md#moe) · [专家并行](topics.md#ep) · [通信重叠](topics.md#overlap)

[MegaScale-MoE · EuroSys 2026](https://doi.org/10.1145/3767295.3769325) · [原图 10 · PDF 第 7 页](https://arxiv.org/pdf/2505.11432#page=7) · [补课视频 · MoE](https://www.youtube.com/watch?v=cKSwj_qZ8Jg)

混合专家模型（MoE）把一批 token 分给不同的专家。MegaScale-MoE 把通信与计算之间的依赖缩小到计算块。某块需要的数据全部到齐，就能开始这块的矩阵乘，同时传输其他块。

![相同三块输入，先全部传完与分块交叠的时间线](guide/figures/frontier/moe.svg)

**先猜**　每块计算 3 ms。前两块各传 2 ms，末块改为传 9 ms。第二块算完后，计算单元会空等几毫秒？

<details>
<summary>读论文 · 为什么局部加速比大，整步省下的时间却有限？</summary>

Jin 等，*MegaScale-MoE: Large-Scale Communication-Efficient Training of Mixture-of-Experts Models in Production*。读图 10c 的远端输入和本地计算块，再看[图 16 及正文](https://arxiv.org/pdf/2505.11432#page=11)。六种模型上的算子内重叠使整次训练迭代耗时减少 7.1%–12.9%。局部通信和计算的改善还要乘上它们在整步中所占的比例。

**工程落点 · 生产训练**　[生产训练案例](https://arxiv.org/pdf/2505.11432#page=12)同时采用多项优化。单独验证通信重叠时，应保持路由、并行度和每个专家的负载不变。

</details>

<details>
<summary>读代码 · 找到计算块真正等待的信号</summary>

**同类工程实现**　ByteDance 的 Flux 提供可读的对照。先找 [发起 AllGather 的流](https://github.com/bytedance/flux/blob/19831ca2d820e3e782ed1d15d8b52d0898b78b26/python/flux/triton/moe_ag_scatter.py#L118-L134)，再看[内核按来源范围等信号，随后执行 tl.dot](https://github.com/bytedance/flux/blob/19831ca2d820e3e782ed1d15d8b52d0898b78b26/python/flux_triton/kernels/moe_ag_scatter.py#L150-L171)。这里能核对等待信号的机制，论文的生产训练系统还包含其他组件。

[本地 overlap](labs/frontier.py#L47) · [核对三组输出](examples/frontier/cases.json#L63)

```bash
python3 labs/frontier.py moe
```

实验假设通信线与计算线各一条、先来先算。每块开工时间取“数据到齐”和“上一块算完”中的较晚者。最后把第三块传输改慢，观察空等。

</details>

**带走一问**　如果整步仍然很慢，怎样区分数据没到和某个专家分到了太多 token？

<details>
<summary>核对思路</summary>

按专家记录 token 数、数据到齐时间和计算起止时间。输入迟到且设备空闲，先查通信。数据早已到齐，只有一个专家算得久，再查路由偏斜。

</details>

[回到第 8 周](weeks/08.md) · [对照 DeepInfer 专家搬运](DeepInfer.md#08)

<a name="roll"></a>

## 04 · 同步强化学习为什么总在等最后一题？

**[后训练](topics.md#post)**　[在线采样](topics.md#rollout) · [长尾采样](topics.md#tailbatch) · [可验证奖励](topics.md#rlvr)

[RollPacker · NSDI 2026](https://www.usenix.org/conference/nsdi26/presentation/gao-wei) · [原图 3 · PDF 第 5 页](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=5) · [作者报告 · USENIX](https://www.youtube.com/watch?v=DzfmJzAzMG0)

同步强化学习要等本批回答生成完再更新模型。RollPacker 在短轮多发一些提示、每题多采一些候选，收够规定数量后结束。未完成的题进入长题队列，后续用当时的策略重新生成。

![RollPacker 固定批次与三轮短题、一轮长题的等待时间](guide/figures/frontier/roll.svg)

**先猜**　同样 12 题，每轮收齐 3 题，短轮同时启动 4 题。如果取消和重采一共多花 12 个时间单位，三短一长还更快吗？

<details>
<summary>读论文 · 怎么确认快了以后还在学同一件事？</summary>

Gao 等，*RollPacker: Taming Long-Tail Rollouts for RL Post-Training with Tail Batching*。在[图 6](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=6)找采样、奖励与训练，再对照[图 16](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=14)。Qwen2.5-14B、长度上限 16K，GPU 数从 32 扩到 128，批量也从 128 扩到 512。按连续 20 步的平均样本吞吐比较，完整系统约为 veRL 的 2.2 倍。系统还改了并行配置、奖励调度和训练流水，不能把这项增益只算给分组。

**工程落点 · 研究原型**　对齐策略版本、每题保留的候选数和最终覆盖的题目。看[图 9 的验证曲线](https://www.usenix.org/system/files/nsdi26-gao-wei.pdf#page=11)，再单列长题正确率。总吞吐衡量不了被放弃的慢答案是否带来选择偏差。

</details>

<details>
<summary>读代码 · 完成一组，为什么还要中止请求？</summary>

[公开调度器的范围说明](https://github.com/Farrrrland/RollPacker/blob/1dc8aae739ec4e5651929bd0c9c225b41dcb30f1/roll/distributed/scheduler/generate_scheduler.py#L587-L604)只承诺基础流程。读[保留够数的候选与取消剩余请求](https://github.com/Farrrrland/RollPacker/blob/1dc8aae739ec4e5651929bd0c9c225b41dcb30f1/roll/distributed/scheduler/generate_scheduler.py#L759-L780)，再对照论文的长题队列。该代码段不能单独验证完整策略。

[本地 tail_batches](labs/frontier.py#L70) · [核对三组输出](examples/frontier/cases.json#L125)

```bash
python3 labs/frontier.py roll
```

这里只模拟提示级完成顺序。短轮记录最先完成的三题，长轮重跑余题，假设时长不变。检查 `accepted` 里 0–11 各出现一次。实际系统要另算取消开销、并发争用和生成内容的变化。

</details>

**带走一问**　只保留最快的候选，即便每条提示最后都训练过，答案长度分布还可能怎样改变？

<details>
<summary>核对思路</summary>

同一题里，短回答可能更容易入选。固定一批提示，对照取消前后的回答长度分布、长题正确率和每题保留数。题目覆盖率相同也可能留下不同的答案。

</details>

[回到第 4 周](weeks/04.md) · [对照 Qwen 的在线更新](Qwen.md#4)

<a name="rag"></a>

## 05 · 文档都见过，为什么缓存没命中？

**[推理与缓存](topics.md#inference)**　[检索增强生成](topics.md#rag) · [前缀缓存](topics.md#prefix) · [模型评测](topics.md#eval)

[ContextPilot · MLSys 2026](https://mlsys.org/2026/papers/7e9c09d9-22d9-51d1-8513-a086c35eb31d) · [原图 5 · PDF 第 8 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=8) · [补课视频 · 共享 KV](https://www.youtube.com/watch?v=Mv8CDV4jpJM)

检索增强生成（RAG）把找到的文档拼进提示。前缀缓存要求从开头起连续一致。ContextPilot 用索引找可对齐的上下文，调整文档排列，再用顺序提示告诉模型原先的相关性排名。

![ContextPilot 将检索顺序和实际输入顺序分开，让共同前缀可复用](guide/figures/frontier/rag.svg)

**先猜**　A、B、D 各有 1,200、800、500 枚 token。把 BAD 改成 ABD 后，额外用 20 枚说明原排名，还要算多少枚？再换掉开头的系统提示呢？

<details>
<summary>读论文 · 吞吐上升，问答质量也会升吗？</summary>

Jiang 等，*ContextPilot: Fast Long-Context Inference via Context Reuse*。[图 3](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=5)看索引与引擎的边界。再读[表 2 的 QASPER 行](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=10)。[多会话实验](https://proceedings.mlsys.org/paper_files/paper/2026/file/b0131b6ee02a00b03fc3320176fec8f5-Paper-Conference.pdf#page=9)在 H100 上用 Qwen3-4B-Instruct-2507，检索前 15 个片段，事先建好索引。对照 Radix Cache，预填充吞吐约为原来的 1.41 倍（46,619.9 ÷ 33,034.6），问答 F1 却从 27.9% 降到 26.8%。

**工程落点 · 开源框架对照**　[vLLM 的自动前缀缓存](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/)说明了可复用的条件。普通前缀缓存不会自动执行论文的文档重排。涉及权限、时间先后或证据冲突时，先固定访问范围与语义顺序。

</details>

<details>
<summary>读代码 · 谁来决定文档次序？</summary>

看 [父节点前缀怎样排在前面](https://github.com/EfficientContext/ContextPilot/blob/76b9dcd3cb15602a10dafc1ce0b155d363a378f3/contextpilot/context_ordering/intra_ordering.py#L160-L189)，再看[从根到叶如何收集文档](https://github.com/EfficientContext/ContextPilot/blob/76b9dcd3cb15602a10dafc1ce0b155d363a378f3/contextpilot/context_ordering/intra_ordering.py#L211-L244)。练习只比较连续前缀，不近似拼接不同位置的 KV。

[本地 reuse](labs/frontier.py#L95) · [核对三组输出](examples/frontier/cases.json#L237)

```bash
python3 labs/frontier.py rag
```

假设同一个模型、权限范围和分块规则，文档边界恰好对齐。这里只计文档和顺序提示。若系统提示改变，旧文档即使顺序一致也不能直接沿用那条前缀。

</details>

**带走一问**　如果两份材料互相矛盾，如何验证重排没有让模型把低优先级的旧材料当成答案？

<details>
<summary>核对思路</summary>

做一组新旧证据冲突且答案已知的题，固定模型、文档和问题，只交换文档位置。对照答案、引用来源和 F1，再看节省的预填充量。若来源被颠倒，应保留原序。

</details>

[回到第 11 周](weeks/11.md) · [对照 DeepInfer 的缓存口径](DeepInfer.md#09)

<a name="pd"></a>

## 06 · 预填充和解码拆开，卡应该怎么分？

**[部署与服务](topics.md#serving)**　[预填充与解码分离](topics.md#split) · [吞吐量](topics.md#throughput) · [TTFT](topics.md#ttft)

[Beyond the Buzz · MLSys 2026](https://mlsys.org/2026/papers/7ed65244-e025-5eb4-9371-c70de15a2664) · [原图 3 · PDF 第 5 页](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=5) · [补课视频 · 分离部署](https://www.youtube.com/watch?v=XiALpGgNC20)

预填充池读入提示，解码池逐步生成回答，中间要传输键值缓存（KV）。先测定延迟目标下两池各自能处理的请求数，再决定卡数配比。输入长度、输出长度或缓存命中变化，合适的配比也会变。

![两组设备通过 KV 链路交接请求，固定八张卡比较不同配比](guide/figures/frontier/pd.svg)

**先猜**　预填充每卡 2 条/秒，解码每卡 6 条/秒，链路最多传 24 条/秒。把两张解码卡改做预填充，整体每秒多接几条？

<details>
<summary>读论文 · 为什么同一张图既能读出 8 倍也能读出 2 倍？</summary>

Mitra 等。会议目录为 *Beyond the Buzz: A Pragmatic Take on Inference Disaggregation*，论文首页题为 *A Pragmatic Exploration of Prefill-Decode Disaggregation in Large Scale Inference*。先看[图 8 的负载差异](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=7)，再读[图 12 的对照组](https://proceedings.mlsys.org/paper_files/paper/2026/file/d49cee5f3a79d97d719df255689d83d7-Paper-Conference.pdf#page=8)。

在 H200、DeepSeek-R1-Distill-Llama-8B、输入 3K、输出 300、到达率 5–45 条/秒的合成负载中，首个 token 的延迟目标和后续 token 间隔目标分别为 200 ms、10 ms。作者报告，按负载动态调整的规划器每秒能按时完成的请求数约为低效 3∶1 静态配置的 8 倍，换成实验中最佳静态配置则约为 2 倍。两者都在比较拆分后的配置。

**工程落点 · 服务框架**　[NVIDIA Dynamo 部署说明](https://docs.nvidia.com/dynamo/knowledge-base/concepts/system-architecture/disaggregated-serving)给出设备池与数据交接关系。上线前仍要用相同总卡数、请求轨迹和延迟门槛比较合部署。

</details>

<details>
<summary>读代码 · 两个池的容量是怎样算出来的？</summary>

[Dynamo Planner](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L175-L187) 分开估计两池。跟进[预填充的首字约束](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L448-L471)和[解码的词间隔约束](https://github.com/ai-dynamo/dynamo/blob/06a718fb4878492485c2a4c246f974b68919352f/components/src/dynamo/planner/core/throughput_scaling.py#L512-L531)。这是当前固定版本的工程路径，论文图 12 使用的是论文实验版本。

[本地 capacity](labs/frontier.py#L118) · [核对三组输出](examples/frontier/cases.json#L266)

```bash
python3 labs/frontier.py pd
```

取两池和链路能力的最小值，得到稳态容量上界。它不含队列波动、冷启动和调度延迟，不能直接预测首字时间或论文中的达标吞吐。

</details>

**带走一问**　当 KV 链路只能承受每秒 8 条时，继续增加预填充卡有用吗？你会先量哪个队列？

<details>
<summary>核对思路</summary>

6 张预填充卡和 2 张解码卡各能处理 12 条/秒，此时上界取三者最小值 8。先看等待交接的 KV 队列和传输时间，再核对解码卡是否在等输入。

</details>

[回到第 12 周](weeks/12.md) · [对照逐请求验收](DeepInfer.md#12)

---

AI 辅助选读与编写，2026-12-29 核对。插图按机制重绘。论文实测保留原文条件，本地算例只演示机制。补课视频用于回顾先修知识，作者报告单独标注。
