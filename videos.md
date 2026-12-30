# 视频顺序表

[学习指南](README.md) · [资料与讲义](resources.md)

按周次、[知识点](topics.md)和观看状态找片段。标签对应选定的时间区间。同一个视频在不同周会有不同重点。请在结束处自行暂停。想中途续看，在对应周课的“记录停点”里填入原片时间。表中的时长按原速计算。

**[昇腾实战选读](Ascend.md)**　按任务点开视频和源码。[CANN 架构](Ascend.md#align) · [AddCustom](Ascend.md#tile) · [HCCL](Ascend.md#train) · [KV 池化](Ascend.md#reuse) · [强化学习实践](Ascend.md#rollout)。现有的流式观测和 PD 分离两段也在实战里复用，以下主课时长不变。

**[前沿系统精读](Frontier.md)**　每讲附先修视频或作者报告，按需回看。想听作者讲解，可从 [GPU MODE 的 FlashAttention-4](https://www.youtube.com/watch?v=kPKKvBqQoFI) 回到[缩放实验](Frontier.md#fa4)，或看 [NSDI 2026 的 RollPacker](https://www.youtube.com/watch?v=DzfmJzAzMG0) 后[重排 12 道题](Frontier.md#roll)。

**[Qwen 小模型实战](Qwen.md)**　[生成与 KV 缓存](Qwen.md#1) → [训练循环](Qwen.md#2) → [回答掩码与 LoRA](Qwen.md#3) → [奖励与策略更新](Qwen.md#4)。先看 [Karpathy 的采样循环](https://www.youtube.com/watch?v=l8pRSuU81PU&t=1860s)。Hugging Face 两场实作分别从 [41:10 的 SFT 代码](https://www.youtube.com/watch?v=rNgUoH7Wbv8&t=2470s) 和 [06:36 的分组采样](https://www.youtube.com/watch?v=ztdTed5egrM&t=396s) 进入。与主线重叠的讲解可直接复习笔记。

**[DeepInfer 专题视频](DeepInfer.md)**　九段中文走读共 1:25:09，按问题重新排序。先看[请求入口 43:23–54:51](https://www.bilibili.com/video/BV1214q6nE1m/?t=2603)，在 [49:59](https://www.bilibili.com/video/BV1214q6nE1m/?t=2999) 暂停，[打开对应的源码和练习](DeepInfer.md#watch2603)。[并行](DeepInfer.md#08) · [缓存](DeepInfer.md#09) · [精度](DeepInfer.md#10) · [调度](DeepInfer.md#11) · [压测](DeepInfer.md#12)。专题单独记录，下面 36 段核心视频的顺序不变。

| 周与课次 | 直接播放 | 原片区间 | 本段长度 | 看完做一道 |
|---|---|---|---:|---|
| [W01 A](weeks/01.md) | [Karpathy · 写一个 GPT](https://www.youtube.com/watch?v=kCc8FmEb1nY&t=472s)<br>[下一词预测](topics.md#next) · [分词](topics.md#tokens) | 07:52–42:13 | 34:21 | [为 0017 写输入和目标](solutions/w01/README.md) |
| [W01 A](weeks/01.md) | [CMU 15-442 · L2 系统分层](https://www.youtube.com/watch?v=nbBCi6SZ8hE&t=377s)<br>[系统分层](topics.md#stack) | 06:17–39:56 | 33:39 | [画出一条请求的四个环节](solutions/w01/README.md) |
| [W01 B](weeks/01.md) | [李宏毅 · 解剖大型语言模型](https://www.youtube.com/watch?v=8iFvM7WUUs8)<br>[logits](topics.md#logits) · [张量形状](topics.md#shape) | 00:00–1:21:40 | 1:21:40 | [标出首 token 来自哪一行](solutions/w01/README.md) |
| [W02 A](weeks/02.md) | [Karpathy · 写一个 GPT](https://www.youtube.com/watch?v=kCc8FmEb1nY&t=2533s)<br>[自注意力](topics.md#attention) · [因果掩码](topics.md#causal) | 42:13–1:48:53 | 1:06:40 | [画长度 4 的因果掩码](solutions/w02/README.md) |
| [W02 B](weeks/02.md) | [CMU 15-442 · L4 自动微分](https://www.youtube.com/watch?v=ChnCy9At32s&t=864s)<br>[反向传播](topics.md#autograd) | 14:24–48:40 | 34:16 | [解释连续两步为何要清梯度](solutions/w02/README.md) |
| [W02 B](weeks/02.md) | [Karpathy · 复现 GPT-2](https://www.youtube.com/watch?v=l8pRSuU81PU&t=2750s)<br>[交叉熵](topics.md#ce) · [单批过拟合](topics.md#fit) | 45:50–1:06:14 | 20:24 | [让 8 条样本过拟合](solutions/w02/README.md) |
| [W03 A](weeks/03.md) | [CS336 · L14 训练数据](https://www.youtube.com/watch?v=5sxHosTLPF8)<br>[数据去重](topics.md#dedup) · [数据泄漏](topics.md#leak) | 全讲 1:24:46 | 1:24:46 | [构造一次验证集泄漏](solutions/w03/README.md) |
| [W03 B](weeks/03.md) | [Karpathy · 优化器和梯度累积](https://www.youtube.com/watch?v=l8pRSuU81PU&t=8095s)<br>[梯度累积](topics.md#accum) · [梯度裁剪](topics.md#gradclip) | 2:14:55–2:46:52 | 31:57 | [手算全局 token 数](solutions/w03/README.md) |
| [W03 B](weeks/03.md) | [Karpathy · 数据与评测](https://www.youtube.com/watch?v=l8pRSuU81PU&t=11421s)<br>[模型评测](topics.md#eval) · [断点恢复](topics.md#resume) | 3:10:21–3:43:05 | 32:44 | [比较恢复前后的参数](solutions/w03/README.md) |
| [W04 A](weeks/04.md) | [CS336 · L15 中期训练、SFT 与 RLHF](https://www.youtube.com/watch?v=2oH6PWPrYFo)<br>[监督微调](topics.md#sft) · [RLHF](topics.md#rlhf) | 全讲 1:19:55 | 1:19:55 | [标出第一个有监督的标签](solutions/w04/README.md) |
| [W04 B](weeks/04.md) | [CS336 · L16 可验证奖励强化学习](https://www.youtube.com/watch?v=dIFAi87Ws4E)<br>[可验证奖励](topics.md#rlvr) · [在线采样](topics.md#rollout) | 全讲 1:15:51 | 1:15:51 | [写一个倒序奖励函数](solutions/w04/README.md) |
| [W05 A](weeks/05.md) | [CS336 · L2 PyTorch 与资源估算](https://www.youtube.com/watch?v=kuYAsz7zspQ)<br>[显存估算](topics.md#memory) · [算术强度](topics.md#intensity) | 全讲 1:17:25 | 1:17:25 | [给模型状态列账](solutions/w05/README.md) |
| [W05 B](weeks/05.md) | [CMU 15-442 · L6 GPU 与 CUDA](https://www.youtube.com/watch?v=ZqZGgwq-TN0)<br>[CUDA 线程块](topics.md#cuda) | 全讲 1:09:04 | 1:09:04 | [找出最后 21 个无效位置](solutions/w05/README.md) |
| [W06 A](weeks/06.md) | [李宏毅 · Flash Attention](https://www.youtube.com/watch?v=vXb2QYOUzl4)<br>[FlashAttention](topics.md#flash) · [矩阵分块](topics.md#tile) | 全讲 49:39 | 49:39 | [对照分块前后中间量](solutions/w06/README.md) |
| [W06 A](weeks/06.md) | [CMU 15-442 · L7 矩阵分块](https://www.youtube.com/watch?v=AScZwwxMQok&t=2174s)<br>[矩阵分块](topics.md#tile) | 36:14–56:08 | 19:54 | [计算最大分数块的大小](solutions/w06/README.md) |
| [W06 B](weeks/06.md) | [CMU 15-442 · L8 在线 softmax](https://www.youtube.com/watch?v=lw8dYsg-a7E&t=756s)<br>[在线 softmax](topics.md#softmax) | 12:36–40:43 | 28:07 | [合并最大值不同的两块](solutions/w06/README.md) |
| [W06 B](weeks/06.md) | [Karpathy · 加速 GPT-2](https://www.youtube.com/watch?v=l8pRSuU81PU&t=4938s)<br>[算子编译](topics.md#compile) · [性能剖析](topics.md#profile) | 1:22:18–2:06:54 | 44:36 | [测量编译首调用与预热](solutions/w06/README.md) |
| [W07 A](weeks/07.md) | [CS336 · L7 并行与集合通信](https://www.youtube.com/watch?v=SzpOcwdIL0Y)<br>[集合通信](topics.md#collective) | 全讲 1:21:03 | 1:21:03 | [拆开一次 all-reduce](solutions/w07/README.md) |
| [W07 B](weeks/07.md) | [Karpathy · 实现 DDP](https://www.youtube.com/watch?v=l8pRSuU81PU&t=10012s)<br>[DDP](topics.md#ddp) · [梯度累积](topics.md#accum) | 2:46:52–3:10:21 | 23:29 | [把两进程改成 2+6 分配](solutions/w07/README.md) |
| [W07 B](weeks/07.md) | [MIT 6.5940 · 分布式训练 I](https://www.youtube.com/watch?v=pU6l6sDQ_SA)<br>[DDP](topics.md#ddp) · [集合通信](topics.md#collective) | 全讲 52:40 | 52:40 | [区分全局 batch 和卡数](solutions/w07/README.md) |
| [W08 A](weeks/08.md) | [CS336 · L8 大规模并行](https://www.youtube.com/watch?v=6-cXp-aOmdg)<br>[FSDP](topics.md#fsdp) · [张量并行](topics.md#tp) | 全讲 1:20:11 | 1:20:11 | [画出 8 卡分组](solutions/w08/README.md) |
| [W08 B](weeks/08.md) | [CS336 · L4 注意力变体与 MoE](https://www.youtube.com/watch?v=cKSwj_qZ8Jg)<br>[MoE 路由](topics.md#moe) · [专家负载均衡](topics.md#balance) | 全讲 1:26:21 | 1:26:21 | [找出最忙的专家](solutions/w08/README.md) |
| [W09 A](weeks/09.md) | [李宏毅 · KV Cache](https://www.youtube.com/watch?v=fDQaadKysSA)<br>[KV Cache](topics.md#kv) · [Prefill](topics.md#prefill) | 全讲 38:34 | 38:34 | [逐步列出 KV 长度](solutions/w09/README.md) |
| [W09 A](weeks/09.md) | [李宏毅 · 推测解码](https://www.youtube.com/watch?v=MAbGgsWKrg8)<br>[推测解码](topics.md#spec) | 全讲 12:42 | 12:42 | [说明草稿验证的成本](solutions/w09/README.md) |
| [W09 A](weeks/09.md) | [CMU 15-442 · L8 解码与缓存](https://www.youtube.com/watch?v=lw8dYsg-a7E&t=3526s)<br>[Decode](topics.md#decode) · [KV Cache](topics.md#kv) | 58:46–1:11:58 | 13:12 | [比较两条路径的 logits](solutions/w09/README.md) |
| [W09 B](weeks/09.md) | [CS336 · L10 推理](https://www.youtube.com/watch?v=EfM546A79aM)<br>[GQA](topics.md#gqa) · [显存估算](topics.md#memory) | 全讲 1:25:30 | 1:25:30 | [按 GQA 头数估算容量](solutions/w09/README.md) |
| [W10 A](weeks/10.md) | [MIT 6.5940 · L5 量化基础](https://www.youtube.com/watch?v=Qg_3N8pdK9s)<br>[低比特量化](topics.md#quant) · [缩放因子](topics.md#scale) | 全讲 1:07:41 | 1:07:41 | [手算一行对称量化](solutions/w10/README.md) |
| [W10 B](weeks/10.md) | [MIT 6.5940 · L13 大模型部署](https://www.youtube.com/watch?v=8TbTEyeQd8I)<br>[异常值](topics.md#outlier) · [低比特量化](topics.md#quant) | 全讲 1:09:20 | 1:09:20 | [把未量化参数加回去](solutions/w10/README.md) |
| [W11 A](weeks/11.md) | [vLLM Office Hours 22 · V1 引擎](https://www.youtube.com/watch?v=jmzIvQZCLZM)<br>[推理引擎](topics.md#engine) · [连续批处理](topics.md#batch) | 全讲 59:07 | 59:07 | [跟踪请求入队与释放](solutions/w11/README.md) |
| [W11 A](weeks/11.md) | [CNCF · vLLM 共享 KV](https://www.youtube.com/watch?v=Mv8CDV4jpJM)<br>[前缀缓存](topics.md#prefix) · [分页缓存](topics.md#paged) | 全讲 19:19 | 19:19 | [算共享前缀节省的块](solutions/w11/README.md) |
| [W11 B](weeks/11.md) | [MIT 6.5940 · L15 长上下文](https://www.youtube.com/watch?v=q0WQyW1inqk)<br>[长上下文](topics.md#context) · [前缀缓存](topics.md#prefix) | 全讲 1:08:41 | 1:08:41 | [调整提示中时间戳的位置](solutions/w11/README.md) |
| [W12 A](weeks/12.md) | [CMU 17-645 · L7 模型部署](https://www.youtube.com/watch?v=8uRqwXK568o)<br>[模型部署](topics.md#deploy) | 全讲 52:37 | 52:37 | [画就绪与回滚边界](solutions/w12/README.md) |
| [W12 A](weeks/12.md) | [CNCF · Kubernetes 推理引擎发布](https://www.youtube.com/watch?v=Kdl9o5U_gFA)<br>[模型部署](topics.md#deploy) · [自动扩缩容](topics.md#autoscale) | 全讲 27:01 | 27:01 | [判断发布卡在哪一步](solutions/w12/README.md) |
| [W12 B](weeks/12.md) | [CNCF · Prefill 与 decode 分离](https://www.youtube.com/watch?v=XiALpGgNC20)<br>[预填充与解码分离](topics.md#split) | 全讲 23:08 | 23:08 | [标出需要搬运的 KV](solutions/w12/README.md) |
| [W12 B](weeks/12.md) | [CNCF · 推理可观测性](https://www.youtube.com/watch?v=TFCx-CixBAM)<br>[可观测性](topics.md#monitor) · [P95](topics.md#p95) | 全讲 23:19 | 23:19 | [追到 P95 那条请求](solutions/w12/README.md) |
| [W12 B](weeks/12.md) | [CNCF · llm-d 自动扩缩容](https://www.youtube.com/watch?v=BiNeepp_4rg)<br>[自动扩缩容](topics.md#autoscale) | 全讲 23:57 | 23:57 | [列出扩容前要看的指标](solutions/w12/README.md) |

全程 30 个不同视频，36 个观看区间，共 29 小时 32 分 50 秒。选修视频不计入。整理日期 2026-12-24。AI 辅助筛选和排程，实际播放、字幕和地区可用性以平台为准。
