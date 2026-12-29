# 知识标签

[学习总览](README.md) · [视频课表](videos.md) · [Qwen 实战](Qwen.md) · [DeepInfer 专题](DeepInfer.md)

在 GitHub 点击知识点名称可以看完整图解。克隆后用浏览器打开[交互版](index.html#topics)，先看线索，试答后再点“看图核对要点”。可回到对应课次，或加入待复习。

[模型基础](#model) · [训练优化](#training) · [数据与评测](#data) · [后训练](#post) · [GPU 与算子](#gpu) · [并行与通信](#parallel) · [推理与缓存](#inference) · [量化与存储](#precision) · [推理调度](#scheduling) · [部署与服务](#serving)

## <a name="model"></a>模型基础

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="stack"></a>**[系统分层](guide/figures/concepts/stack.svg)** | ML systems / 框架与算子 | 一次模型调用经过哪些层次？ | 从框架发起的运算，向下追到具体算子、数据所在的存储和执行它的设备。再问哪些工作能并行。 | [W01](weeks/01.md) |
| <a name="tokens"></a>**[分词](guide/figures/concepts/tokens.svg)** | tokenizer / token / BPE / 词元 | 一句话改一个空格，token 数会不会变？ | 先看分词器输出的 ID 序列。空格可能和相邻文字一起编码，字符数相同也可能切出不同数量的 token。 | [W01](weeks/01.md) · [Qwen 分词](examples/w01/qwen-spaces.json#L4) |
| <a name="next"></a>**[下一词预测](guide/figures/concepts/next.svg)** | next-token prediction / 标签移位 | 11 枚连续 token 能构造几对相邻输入和目标？ | 10 对。输入取前 10 枚，目标取后 10 枚。等号那一行负责预测答案的第一枚。 | [W01](weeks/01.md) · [输入与目标](examples/w01/w01-base.json#L19) |
| <a name="shape"></a>**[张量形状](guide/figures/concepts/shape.svg)** | tensor shape / batch / 序列长度 | 怎样从两条样本、每条 10 个位置、词表 13 项写出输出形状？ | 按批次、位置、候选词的顺序排列，得到 [2,10,13]。最后一维才是每个位置要比较的候选。 | [W01](weeks/01.md) · [输出形状](examples/w01/w01-base.json#L35) |
| <a name="logits"></a>**[logits](guide/figures/concepts/logits.svg)** | 未归一化分数 / 词表分数 | 给一个没有右侧填充的前缀，生成第一枚新词要读哪一行？ | 读最后一个输入位置的词表分数。贪心解码直接取最大项，按概率采样则先把分数转成分布。 | [W01](weeks/01.md) |
| <a name="attention"></a>**[自注意力](guide/figures/concepts/attention.svg)** | self-attention / QKV / 多头注意力 | 一行输出需要哪些位置的信息？ | 当前查询 Q 与可见位置的键 K 算相关性，再用归一化后的权重对值 V 加权。多头分别计算，再汇合。 | [W02](weeks/02.md) |
| <a name="causal"></a>**[因果掩码](guide/figures/concepts/causal.svg)** | causal mask / 因果遮罩 | 改写未来的输入，前面的预测应该变吗？ | 在关闭随机性的因果模型里，前面的预测应在数值容差内保持不变。用下三角图检查每行能看到哪些位置。 | [W01](weeks/01.md) · [W02](weeks/02.md) · [改写未来](examples/w01/w01-base.json#L41) |
| <a name="transformer"></a>**[Transformer](guide/figures/concepts/transformer.svg)** | 残差连接 / 归一化 / FFN | 注意力与前馈层分别在哪个维度交换信息？ | 注意力让不同位置共享信息，前馈层对每个位置分别做特征变换。残差连接保留一条直接路径。 | [W02](weeks/02.md) |

## <a name="training"></a>训练优化

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="ce"></a>**[交叉熵](guide/figures/concepts/ce.svg)** | cross entropy / CE / NLL / 负对数似然 | 正确词的预测概率从 0.1 变成 0.5，单个位置的损失往哪边走？ | 正确词概率越高，负对数越小。汇总时先确定哪些目标有效，再除以有效目标数。 | [W02](weeks/02.md) · [Qwen 2](Qwen.md#2) |
| <a name="autograd"></a>**[反向传播](guide/figures/concepts/autograd.svg)** | autograd / backward / 自动微分 | 一个参数同时影响两条计算路径，梯度怎样合并？ | 两条路径的贡献相加。跨训练步保留的旧梯度也会累加，所以独立更新前要清掉不需要的梯度。 | [W02](weeks/02.md) |
| <a name="optim"></a>**[优化器](guide/figures/concepts/optim.svg)** | optimizer / AdamW / 参数更新 | 恢复训练时只载入模型权重，下一步还会相同吗？ | AdamW 还使用步数和一阶、二阶矩估计。恢复权重后还要恢复这些状态，并对齐后续数据。 | [W03](weeks/03.md) · [W05](weeks/05.md) |
| <a name="lr"></a>**[学习率](guide/figures/concepts/lr.svg)** | learning rate / LR | 梯度范数大于零，参数就一定会变化吗？ | 本课把学习率设为零，反向传播仍能得到梯度，优化器对参数的更新量却是零。 | [W02](weeks/02.md) · [学习率 0.004](examples/w02/w02-base.json#L24) · [学习率 0](examples/w02/w02-freeze.json#L24) |
| <a name="fit"></a>**[单批过拟合](guide/figures/concepts/fit.svg)** | overfit one batch / 过拟合 | 模型记住一小批数据，能证明什么？ | 这说明这条训练路径有能力拟合样本。要判断能否泛化，还得换成留出的样本测。 | [W02](weeks/02.md) · [训练与留出](examples/w02/w02-base.json#L46) |
| <a name="accum"></a>**[梯度累积](guide/figures/concepts/accum.svg)** | gradient accumulation / microbatch | 每卡每次 4 条，累积 8 次，数据并行度 2，一次更新看多少条？ | 4 × 8 × 2 = 64 条。记录更新次数时也记下有效 token 数，便于比较不同批次设计。 | [W03](weeks/03.md) · [W07](weeks/07.md) |
| <a name="gradclip"></a>**[梯度裁剪](guide/figures/concepts/gradclip.svg)** | gradient clipping / grad norm | 怎样知道本次梯度是否触发了裁剪？ | 先看裁剪前的总范数，再和阈值比较。超过阈值时按比例缩小梯度，之后才执行参数更新。 | [Qwen 2](Qwen.md#2) |
| <a name="weighting"></a>**[有效词元加权](guide/figures/concepts/weighting.svg)** | token weighting / 有效 token / 归一化 | 两组平均损失是 1 和 3，各含 2 和 6 个有效目标，总均值是多少？ | 先还原损失总和，再除以有效目标总数，得到 (1 × 2 + 3 × 6) ÷ 8 = 2.5。 | [W07](weeks/07.md) · [Qwen 2](Qwen.md#2) |
| <a name="pretrain"></a>**[预训练](guide/figures/concepts/pretrain.svg)** | pretraining / 语言建模 | 没有人逐句标答案，下一词训练的目标从哪里来？ | 相邻位置天然提供目标。第 3 周从随机参数起步，Qwen 的继续训练从已有权重起步，两者都可用下一词目标。 | [W03](weeks/03.md) · [Qwen 2](Qwen.md#2) |
| <a name="cpt"></a>**[继续训练](guide/figures/concepts/cpt.svg)** | continued pretraining / CPT / 领域语料 | 用没标答案的工单训练，模型直接学习了什么？ | 训练信号来自正文的下一枚 token。语言建模损失能下降，工单类别正确率仍可能不变。 | [Qwen 2](Qwen.md#2) · [原模型](examples/qwen/base.json#L13) · [继续训练](examples/qwen/lm.json#L61) |

## <a name="data"></a>数据与评测

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="dedup"></a>**[数据去重](guide/figures/concepts/dedup.svg)** | deduplication / 近重复 | 只在训练集和验证集内部分别去重，会漏掉哪类重复？ | 同一条记录可能在两个集合里各留一份。先确定跨集合的去重键和保留顺序，再核对两侧的交集。 | [W03](weeks/03.md) · [跨集检查](examples/w03/w03-base.json#L21) |
| <a name="leak"></a>**[数据泄漏](guide/figures/concepts/leak.svg)** | data leakage / 训练验证切分 | 调参时反复查看测试集，为什么会影响最后的成绩？ | 选择模型时已经间接使用了测试集信息。调试留给开发集，测试集留到版本确定后再使用。 | [W03](weeks/03.md) · [Qwen 验收](Qwen.md#board) |
| <a name="resume"></a>**[断点恢复](guide/figures/concepts/resume.svg)** | checkpoint / resume / 快照 | 两次训练的正确率相同，怎样进一步验证恢复路径？ | 让两条路径从同一批数据继续，比较更新后的最大参数差，并核对优化器、随机状态和数据位置。 | [W03](weeks/03.md) · [保留优化器](examples/w03/w03-base.json#L47) · [重置优化器](examples/w03/w03-noopt.json#L47) |
| <a name="eval"></a>**[模型评测](guide/figures/concepts/eval.svg)** | evaluation / validation / 泛化 / 准确率 | 格式全对、目标全对、平均奖励能互相替代吗？ | 先分清计分单位。格式检查只管答案能否解析，完全正确要求所有字段都对，平均奖励还可能计入部分分。 | [Qwen 验收](Qwen.md#board) · [W03](weeks/03.md) |
| <a name="control"></a>**[对照实验](guide/figures/concepts/control.svg)** | ablation / 控制变量 / 可复现性 | 比较训练步数时，还有哪些条件必须对齐？ | 固定起点、数据、顺序、随机种子和学习率。若同时改了多个条件，结果只说明整套配方有差异。 | [W02](weeks/02.md) · [Qwen 验收](Qwen.md#board) |

## <a name="post"></a>后训练

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="sft"></a>**[监督微调](guide/figures/concepts/sft.svg)** | SFT / supervised fine-tuning | 怎样用示范教模型把急件分到物流组？ | 把工单作为提示，把正确编码和结束符作为监督目标。用哪些位置计算损失，由标签掩码决定。 | [W04](weeks/04.md) · [Qwen 3](Qwen.md#3) |
| <a name="lora"></a>**[LoRA](guide/figures/concepts/lora.svg)** | 低秩适配 / 参数高效微调 / PEFT | 冻结原权重后，训练还能改变什么？ | 给线性层加一条低秩增量路径。输入宽 m、输出宽 n、秩为 r 时，两块无偏置增量矩阵共有 r × (m + n) 个参数。 | [W04](weeks/04.md) · [Qwen 3](Qwen.md#3) |
| <a name="mask"></a>**[损失掩码](guide/figures/concepts/mask.svg)** | loss mask / 标签掩码 / -100 | 提示不计损失，模型还看得到提示吗？ | 看得到。这里 −100 让对应标签不计分。因果掩码另管能看见哪些位置。先确认移位由脚本还是模型完成。 | [W04](weeks/04.md) · [Qwen 3](Qwen.md#3) |
| <a name="dpo"></a>**[DPO](guide/figures/concepts/dpo.svg)** | 直接偏好优化 / 偏好对 | 只有两条预先写好的偏好回答，能怎样训练？ | 分别给偏好与非偏好回答算对数概率，再和冻结参考策略的差值比较。经典 DPO 使用这对固定回答。 | [W04](weeks/04.md) · [Qwen 4](Qwen.md#4) |
| <a name="rlhf"></a>**[RLHF](guide/figures/concepts/rlhf.svg)** | 人类反馈强化学习 / human feedback | 人的偏好怎样变成经典 RLHF 的训练信号？ | 先用人类偏好数据学习奖励模型，再用它评价策略生成的回答。第 4 周的倒序题则可以直接用规则核验。 | [W04](weeks/04.md) · [CS336 L15](https://www.youtube.com/watch?v=2oH6PWPrYFo) |
| <a name="rlvr"></a>**[可验证奖励](guide/figures/concepts/rlvr.svg)** | RLVR / 强化学习 / 验证器 | 倒序答案少了结束符，验证器会给分吗？ | 第 4 周要求逐字符完全匹配并含结束符。Qwen 工单先检查两位格式，再分别给类别和紧急度打分。 | [W04](weeks/04.md) · [Qwen 4](Qwen.md#4) |
| <a name="tailbatch"></a>**[长尾采样](guide/figures/concepts/tailbatch.svg)** | tail batching / RollPacker | 慢题在短轮被取消，还需要做什么？ | 把落下的提示移入长题队列，用新一轮策略重新生成。核对题目覆盖与额外采样工作。 | [RollPacker](Frontier.md#roll) · [长轮题号](examples/frontier/cases.json#L205) |
| <a name="rollout"></a>**[在线采样](guide/figures/concepts/rollout.svg)** | rollout / on-policy / 策略更新 | 一轮在线学习的候选回答从哪里来？ | 让当前策略先生成，再按实际生成的内容判分。记录产生这些动作的概率，才知道要鼓励或抑制哪条路径。 | [W04](weeks/04.md) · [Qwen 4](Qwen.md#4) |
| <a name="grpo"></a>**[GRPO](guide/figures/concepts/grpo.svg)** | 组相对策略优化 / Group Relative Policy Optimization | 同一道题采样多次有什么用？ | 可以比较组内相对奖励。若所有回答同分，单靠这组奖励无法区分好坏。Qwen 实验用的是留一法基线。 | [W04](weeks/04.md) · [Qwen 4](Qwen.md#4) |
| <a name="rloo"></a>**[RLOO](guide/figures/concepts/rloo.svg)** | REINFORCE / 留一法 / 优势 / advantage | 一组奖励为 1、0.5、0，最高分回答的优势是多少？ | 排除自己，另外两项的均值为 0.25。优势是 1 − 0.25 = 0.75。整组同分时，本课跳过更新。 | [Qwen 4](Qwen.md#4) |

## <a name="gpu"></a>GPU 与算子

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="memory"></a>**[显存估算](guide/figures/concepts/memory.svg)** | 显存账本 / optimizer states / 字节数 | 模型文件能装下，训练为什么还可能超出显存？ | 除了权重，还要给梯度、优化器状态、激活和临时张量留空间。分别估算，再与同一口径的实测对照。 | [W05](weeks/05.md) · [Qwen 设备](Qwen.md#cloud) |
| <a name="intensity"></a>**[算术强度](guide/figures/concepts/intensity.svg)** | arithmetic intensity / Roofline / FLOPs | 同样的计算量，读写字节数减半，算术强度怎么变？ | 算术强度是运算量除以读写量，因此会翻倍。实际速度还取决于机器的带宽与算力上限。 | [W05](weeks/05.md) |
| <a name="cuda"></a>**[CUDA 线程块](guide/figures/concepts/cuda.svg)** | thread block / grid / 访存边界 | 1,003 个元素，每块 128 个线程，最后一块有多少个无效线程？ | 需要 8 块，共 1,024 个线程。尾部 21 个线程必须在读写前检查下标。 | [W05](weeks/05.md) |
| <a name="tile"></a>**[矩阵分块](guide/figures/concepts/tile.svg)** | tiling / tile / 共享内存 | 一块数据搬到更近的存储以后，靠什么节省访存？ | 让多个计算重复用这块数据，减少反复读取。块太大也可能占满片上资源，收益要实测。 | [W06](weeks/06.md) |
| <a name="softmax"></a>**[在线 softmax](guide/figures/concepts/softmax.svg)** | online softmax / 数值稳定性 / 归一化 | 用自然指数，基准从 2 换到 5，旧的分子和分母要乘什么？ | 都乘 exp(2 − 5)。精读的分数已换到以 2 为底的坐标，那里从 2 换到 5 要乘 2 的 −3 次方。沿用旧基准时缩放倍数为 1。 | [W06](weeks/06.md) · [FlashAttention-4](Frontier.md#fa4) |
| <a name="flash"></a>**[FlashAttention](guide/figures/concepts/flash.svg)** | 分块注意力 / IO-aware attention | 没有存完整注意力分数矩阵，哪些量还要跨块保留？ | 逐行保留运行最大值、归一化分母和加权输出的累积信息。主要省去中间矩阵的读写与存储。 | [W06](weeks/06.md) · [分块记录](examples/w06/w06-base.json#L20) |
| <a name="profile"></a>**[性能剖析](guide/figures/concepts/profile.svg)** | profiling / Profiler / 预热 / 计时 | 一次调用变慢，怎样区分初始化、拷贝和算子耗时？ | 把第一次执行与预热后的多次执行分开，说明是否含拷贝，并在异步设备上对齐计时边界。 | [W05](weeks/05.md) · [W06](weeks/06.md) |
| <a name="compile"></a>**[算子编译](guide/figures/concepts/compile.svg)** | torch.compile / Triton / 融合 | 为什么首次编译的用时不代表稳态速度？ | 第一次可能要捕获计算并生成内核。单独记录编译成本，再比较固定输入下预热后的执行时间。 | [W06](weeks/06.md) · [CPU 计时](examples/w06/compile-inductor.json#L5) |
| <a name="graphs"></a>**[CUDA Graph](guide/figures/concepts/graphs.svg)** | 图回放 / CUDA Graphs | 图回放主要想缩短哪段等待？ | 重复提交一组设备操作时可以减少主机逐个发起操作的开销。入口允许使用图，还要测实际是否获益。 | [DeepInfer 08](DeepInfer.md#08) |

## <a name="parallel"></a>并行与通信

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="collective"></a>**[集合通信](guide/figures/concepts/collective.svg)** | collectives / all-reduce / all-gather / reduce-scatter | 求和 all-reduce 结束后，哪些进程拿到完整结果？ | 所有参与进程都拿到相同的完整和。可以用先分片归约、再收集各片的方式理解它。 | [W07](weeks/07.md) |
| <a name="ddp"></a>**[DDP](guide/figures/concepts/ddp.svg)** | 分布式训练 / 数据并行 / data parallelism / DP | 两张卡分别处理 2 和 6 条等长样本，直接平均局部均值会怎样？ | 两组会各占一半。若要求每条样本等权，反向前分别乘 0.5 与 1.5，再做两进程平均。 | [W07](weeks/07.md) |
| <a name="fsdp"></a>**[FSDP](guide/figures/concepts/fsdp.svg)** | 全分片数据并行 / 参数分片 / ZeRO | 切分训练状态省了什么，又引入哪些通信？ | 常驻的参数、梯度和优化器状态可分片。执行某层前需要聚合所需参数，归约梯度后再保留各自的片。 | [W07](weeks/07.md) · [W08](weeks/08.md) |
| <a name="tp"></a>**[张量并行](guide/figures/concepts/tp.svg)** | tensor parallelism / TP / 矩阵切分 | 按归约维切开矩阵乘法，最后应该把各片拼接还是相加？ | 每片只提供相同输出位置上的部分和，恢复完整输出要相加。若切的是输出维，合并方式随之改变。 | [W08](weeks/08.md) |
| <a name="pp"></a>**[流水线并行](guide/figures/concepts/pp.svg)** | pipeline parallelism / PP / 气泡 | 为什么把层分到多张卡后还要划分微批次？ | 不同微批次可以同时处在不同阶段，减少前后阶段空等。启动和排空仍会留下空闲时间。 | [W08](weeks/08.md) |
| <a name="moe"></a>**[MoE 路由](guide/figures/concepts/moe.svg)** | 混合专家 / mixture of experts / Top-k | 总专家数翻倍，每个 token 的专家计算量也会翻倍吗？ | 先看每个 token 实际选择的专家数和每位专家的规模。再检查分发、合并和热点带来的代价。 | [W08](weeks/08.md) |
| <a name="ep"></a>**[专家并行](guide/figures/concepts/ep.svg)** | expert parallelism / EP / DeepEP | 专家分布在多张卡上，一批 token 如何找到各自的专家？ | 先按路由结果分发 token，在持有专家的设备上计算，再合并输出。调整权重位置是另一项操作。 | [W08](weeks/08.md) · [DeepInfer 08](DeepInfer.md#08) |
| <a name="overlap"></a>**[通信重叠](guide/figures/concepts/overlap.svg)** | communication overlap / GroupedGEMM | 第一个计算块最早何时能开工？ | 所需输入都已到达，计算资源也已空闲，两个条件必须同时满足。 | [MegaScale-MoE](Frontier.md#moe) · [通信空等](examples/frontier/cases.json#L135) |
| <a name="balance"></a>**[专家负载均衡](guide/figures/concepts/balance.svg)** | EPLB / 热点专家 / expert load balancing | 卡 0 原有 E0、E1、E2，新目标是 E2、E1、E4，谁要跨卡取回？ | 单副本练习里 E1 原位保留，E2 在本卡复制，只有 E4 需要跨卡。代价取决于专家原本在哪里。 | [DeepInfer 08](DeepInfer.md#08) · [W08](weeks/08.md) · [权重去向](examples/deepinfer/walkthrough.json#L24) |
| <a name="cp"></a>**[上下文并行](guide/figures/concepts/cp.svg)** | context parallelism / CP | 8 张卡每两张合算一个上下文，能组成几组？ | 按本课的离线入口是 4 组，设备总数为 DP × CP。专家并行可复用这些设备，不能再乘一次 EP。 | [DeepInfer 08](DeepInfer.md#08) · [八卡分组](examples/deepinfer/walkthrough.json#L8) |

## <a name="inference"></a>推理与缓存

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="sampling"></a>**[解码策略](guide/figures/concepts/sampling.svg)** | sampling / 贪心解码 / 受限解码 / 温度 | 强制只输出合法工单编码，能保证分到正确的部门吗？ | 限制候选只能保证形式。先比较格式合格数，再比较同一批工单上真正分对的条数。 | [Qwen 1](Qwen.md#1) · [W01](weeks/01.md) |
| <a name="prefill"></a>**[Prefill](guide/figures/concepts/prefill.svg)** | 预填充 / 提示处理 | 处理完提示，生成第一枚新 token 还需要从头再算提示吗？ | 预填充已经给出最后一个提示位置的分数，可以直接从中选第一枚新 token。后续生成再消费它。 | [W09](weeks/09.md) · [DeepInfer 09](DeepInfer.md#09) · [首轮前向](examples/w09/w09-base.json#L19) |
| <a name="decode"></a>**[Decode](guide/figures/concepts/decode.svg)** | 逐词解码 / 自回归生成 | 已经选出最后一枚 token，它的 KV 一定写入了吗？ | 选出和送入模型是两个时刻。如果选完即停，最后一枚还没有经历下一次前向。 | [W09](weeks/09.md) · [解码轨迹](examples/w09/w09-base.json#L27) |
| <a name="kv"></a>**[KV Cache](guide/figures/concepts/kv.svg)** | 键值缓存 / KV 缓存 | 输入 6 枚，再生成 5 枚，为什么最后一次前向后缓存长 10？ | 预填充写入 6 枚。生成第 2 至第 5 枚时又送入 4 枚。最后选出的那一枚还没有送回去。 | [W09](weeks/09.md) · [Qwen 1](Qwen.md#1) · [DeepInfer 09](DeepInfer.md#09) · [读入长度](examples/w09/w09-base.json#L27) |
| <a name="rag"></a>**[检索增强生成](guide/figures/concepts/rag.svg)** | RAG / retrieval-augmented generation | 有两份相同文档，一定能直接复用缓存吗？ | 检索结果会组成模型输入。文档相同仍要检查顺序、开头的提示和缓存是否有效。 | [ContextPilot](Frontier.md#rag) · [排好文档](examples/frontier/cases.json#L310) |
| <a name="gqa"></a>**[GQA](guide/figures/concepts/gqa.svg)** | 分组查询注意力 / KV 头 / grouped-query attention | 有 14 个查询头、2 个 KV 头，估算 KV 容量用哪个？ | 用 2 个 KV 头。未压缩、无共享的理想缓存每个位置占 2 × 层数 × KV 头数 × 头维度 × 元素字节数。 | [W09](weeks/09.md) · [头数配置](examples/w01/qwen-tokenizer.json#L14) |
| <a name="spec"></a>**[推测解码](guide/figures/concepts/spec.svg)** | speculative decoding / DSpark / 草稿验证 | 草稿模型一次提议 5 枚，就一定能多输出 5 枚吗？ | 目标模型仍要验证候选。要同时看接受了多少和验证每一步花了多长时间。 | [W09](weeks/09.md) · [DeepInfer 11](DeepInfer.md#11) |
| <a name="accept"></a>**[草稿接受率](guide/figures/concepts/accept.svg)** | acceptance rate / MTP | 计数 6∶4、0∶0、6∶3 中，草稿接受率是多少？ | 在这版 DeepInfer 中，每个非空对两侧各扣一枚主模型 token。得到 5 ÷ 10 = 50%。没有草稿时该比率无定义。 | [DeepInfer 11](DeepInfer.md#11) · [草稿计数](examples/deepinfer/w11.json#L2) |
| <a name="swa"></a>**[滑动窗口](guide/figures/concepts/swa.svg)** | sliding window attention / SWA / 回退余量 | 只看最近 128 个位置，为什么运行时可能需要 144 个槽？ | 本课固定版开启草稿、模型最大宽度为 5 且业务回退上限为 1 时，额外预留 3 × 5 + 1 个槽。 | [DeepInfer 09](DeepInfer.md#09) · [窗口和槽数](examples/deepinfer/walkthrough.json#L35) |
| <a name="yoco"></a>**[YoCo](guide/figures/concepts/yoco.svg)** | 跨层 KV 复用 / 预填充截断 / compact | 看到 140 和 144，哪个是示例里末尾查询的保留数？ | 裸传截断开关时保留 140 个查询。144 是本例推理环的槽数。用八格练习检查滑窗和末尾保留区的交集。 | [DeepInfer 09](DeepInfer.md#09) · [八格练习](examples/deepinfer/yoco.json#L4) · [保留区](examples/deepinfer/walkthrough.json#L41) |
| <a name="context"></a>**[长上下文](guide/figures/concepts/context.svg)** | long context / 提示长度 | 输入长和输出长分别增加了哪一段工作？ | 更长的未命中输入会增加预填充工作。更多输出通常意味着更多轮逐步解码，读写的缓存也会变化。 | [W09](weeks/09.md) · [W11](weeks/11.md) |

## <a name="precision"></a>量化与存储

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="quant"></a>**[低比特量化](guide/figures/concepts/quant.svg)** | quantization / INT4 / INT8 / 权重量化 | 从 8 位降到 4 位，整个模型的占用一定减半吗？ | 先看哪些张量真的改变了格式，再把缩放、对齐和未量化的部分加回来。还要单独测运行速度。 | [W10](weeks/10.md) |
| <a name="scale"></a>**[缩放因子](guide/figures/concepts/scale.svg)** | scale / 分组量化 / per-channel | 同样用 4 位，为什么按行量化与整张矩阵共享尺度的误差不同？ | 缩放因子决定可表示的范围和间隔。分组改变哪些数共用尺度，也改变要存多少个尺度。 | [W10](weeks/10.md) · [DeepInfer 10](DeepInfer.md#10) |
| <a name="outlier"></a>**[异常值](guide/figures/concepts/outlier.svg)** | outlier / 离群值 | 只改了第二行的极大值，第一行的量化结果也可能变吗？ | 整张矩阵共享尺度时会相互影响。改成逐行尺度后，本课的另一行不会跟着改变。 | [W10](weeks/10.md) · [峰值 1](examples/w10/outlier.json#L11) · [峰值 32](examples/w10/outlier.json#L28) |
| <a name="packing"></a>**[位打包](guide/figures/concepts/packing.svg)** | bit packing / 有效字节 / 元数据 | 15 个 4 位码值紧密连续打包，最少占多少整字节？ | 60 位需要向上取整到 8 字节。逐行对齐、缩放因子和其他元数据要另外计算。 | [W10](weeks/10.md) |
| <a name="fp4"></a>**[FP4](guide/figures/concepts/fp4.svg)** | 四位浮点 / Indexer KV / 索引缓存 | 128 维索引向量为什么占 68 字节？ | 在本课的索引缓存布局中，两个码值占 1 字节，每 32 个值再带 1 字节尺度。64 + 4 = 68。 | [DeepInfer 10](DeepInfer.md#10) · [索引字节](examples/deepinfer/w10.json#L3) |
| <a name="error"></a>**[数值误差](guide/figures/concepts/error.svg)** | 最大绝对误差 / RMSE / 容差 | 两条路径生成了相同文本，还需要检查什么？ | 比较逐位置的分数差和约定容差。相同的最高分项并不要求整个分数向量完全相同。 | [W09](weeks/09.md) · [W10](weeks/10.md) |

## <a name="scheduling"></a>推理调度

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="engine"></a>**[推理引擎](guide/figures/concepts/engine.svg)** | inference engine / vLLM / worker / 系统分层 | 一条请求从入口到设备，谁选批次，谁发起计算？ | 调度器选择本轮处理的请求，执行端接收批次并调用模型。沿同一个请求编号追踪入队和返回。 | [W11](weeks/11.md) · [DeepInfer 请求图](DeepInfer.md#trace) |
| <a name="batch"></a>**[连续批处理](guide/figures/concepts/batch.svg)** | continuous batching / 固定批处理 / 调度 | 短请求先结束后，空闲槽位什么时候能接下一条请求？ | 连续批处理可以在后续调度轮次补入新请求。若一批请求恰好同时结束，这种优势可能很小。 | [W11](weeks/11.md) · [固定批次](examples/w11/w11-base.json#L26) · [连续补位](examples/w11/w11-base.json#L65) |
| <a name="prefix"></a>**[前缀缓存](guide/figures/concepts/prefix.svg)** | prefix caching / 共享 KV / 缓存命中 | 把时间戳挪到提示最前面，为什么可能让命中变少？ | 复用依赖从开头连续相同的内容和兼容条件。开头变化会更早截断可复用前缀。 | [W11](weeks/11.md) · [DeepInfer 09](DeepInfer.md#09) |
| <a name="paged"></a>**[分页缓存](guide/figures/concepts/paged.svg)** | PagedAttention / block KV / 块共享 | 共同前缀长 9 个 token，每块 4 个，本课能直接共享几整块？ | 取整后能共享 2 个完整块。剩下 1 个位置落在尾块，本课的简化规则不直接共享这一块。 | [W11](weeks/11.md) |
| <a name="async"></a>**[异步调度](guide/figures/concepts/async.svg)** | asynchronous scheduling / ZOS / 在途结果 | 异步执行连续提交两轮后，为什么还要排空一次？ | 第 2 轮处理的是第 1 轮结果，第 2 轮自己的结果仍然在途。退出前需要把它回收。 | [DeepInfer 11](DeepInfer.md#11) · [末尾排空](examples/deepinfer/walkthrough.json#L108) |
| <a name="split"></a>**[预填充与解码分离](guide/figures/concepts/split.svg)** | PD 分离 / disaggregated serving | 预填充和解码分到不同设备，两端需要交接什么？ | 解码端要拿到可用的 KV 状态和请求信息。拆分可以独立分配资源，也引入传输和协调成本。 | [W12](weeks/12.md) · [DeepInfer 12](DeepInfer.md#12) |

## <a name="serving"></a>部署与服务

| 知识点 | 检索词 | 先回想 | 核对要点 | 对应材料 |
|---|---|---|---|---|
| <a name="deploy"></a>**[模型部署](guide/figures/concepts/deploy.svg)** | 部署回滚 / Kubernetes / 版本切换 | 新模型文件已经写好，怎样验证正在服务的确实是它？ | 重启并核对加载的阶段与版本，用同一条请求比较直接调用和服务响应，保留可切回的旧版本。 | [Qwen 1](Qwen.md#1) · [W12](weeks/12.md) |
| <a name="http"></a>**[HTTP 服务](guide/figures/concepts/http.svg)** | API / SSE / 流式响应 | 收到第一个网络事件，能直接当作首枚 token 吗？ | 先识别携带 token 的事件。角色信息和结束信号不计入，值为 0 的 token ID 仍有效。 | [W12](weeks/12.md) · [Qwen 1](Qwen.md#1) |
| <a name="ttft"></a>**[TTFT](guide/figures/concepts/ttft.svg)** | 首字延迟 / 首词时间 / time to first token | 首枚 token 变慢，先在哪两个时刻打点？ | 从客户端发出请求前计到收到第一枚有效 token。再配对服务端排队记录，判断等待发生在哪里。 | [W12](weeks/12.md) · [DeepInfer 12](DeepInfer.md#12) |
| <a name="tpot"></a>**[TPOT](guide/figures/concepts/tpot.svg)** | 每输出词元耗时 / time per output token | 收到 5 枚 token，首枚到末枚之间有几个间隔？ | 有 4 个间隔。按本课定义，首末到达时间差除以 4。只有一枚时没有可供平均的后续间隔。 | [W12](weeks/12.md) |
| <a name="queue"></a>**[请求排队](guide/figures/concepts/queue.svg)** | queueing / 并发 / queue_ms | 并发变大后，怎样检查首字延迟是否主要花在排队上？ | 固定输入长度和缓存条件，对同一条请求比较排队与首字时间，再改变并发复测。 | [W12](weeks/12.md) · [DeepInfer 12](DeepInfer.md#12) · [请求 31](examples/w12/w12-cached-raw.csv#L225) |
| <a name="throughput"></a>**[吞吐量](guide/figures/concepts/throughput.svg)** | throughput / TPS / tokens per second / 步速 | 每卡每秒生成更多 token，单个用户也会收得更快吗？ | 并发请求数增加时，每卡总输出可能上升，单个请求的步速却下降。先写清分母和接受率假设。 | [DeepInfer 12](DeepInfer.md#12) · [W12](weeks/12.md) · [两组负载](examples/deepinfer/teaching.jsonl#L1) |
| <a name="p95"></a>**[P95](guide/figures/concepts/p95.svg)** | 第 95 百分位 / 尾延迟 / percentile | 可以用 P95 首字时间减去 P95 排队时间，估算那一条的计算时间吗？ | 两个分位数可能属于不同请求。先按首字时间排序，找到对应请求，再读同一行的排队时间。 | [W12](weeks/12.md) · [DeepInfer 12](DeepInfer.md#12) · [请求 31](examples/w12/w12-cached-raw.csv#L225) · [请求 51](examples/w12/w12-cached-raw.csv#L245) |
| <a name="monitor"></a>**[可观测性](guide/figures/concepts/monitor.svg)** | observability / 排障 / 指标 | 客户端报慢，为什么还要保留引擎和设备侧记录？ | 用户端时钟能看到体验，队列、缓存与设备记录帮助定位原因。用同一个请求或时间窗把它们对齐。 | [W12](weeks/12.md) |
| <a name="autoscale"></a>**[自动扩缩容](guide/figures/concepts/autoscale.svg)** | autoscaling / 副本数 | 看见请求排队就加副本，为什么还可能来不及？ | 新副本要经过资源分配、加载与预热。观察等待队列、缓存压力和就绪时间，才能判断扩容何时生效。 | [W12](weeks/12.md) |

本索引与原创图解由 AI 辅助编写。示意图按本课设置简化，图中教学数字用于说明原理。引用课程记录时可沿最后一列核对数据。架构图可参照 [Transformer](https://arxiv.org/abs/1706.03762)、[LoRA](https://arxiv.org/abs/2106.09685)、[DPO](https://arxiv.org/abs/2305.18290)、[FlashAttention](https://arxiv.org/abs/2205.14135)、[GQA](https://arxiv.org/abs/2305.13245) 与 [PagedAttention](https://arxiv.org/abs/2309.06180) 原文。
