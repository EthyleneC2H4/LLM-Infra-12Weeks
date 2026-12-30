# 课程、项目与教材怎么选

[总指南](README.md) · [逐段视频](videos.md) · [运行实验](labs/README.md) · [结业复盘](review.md)

只想知道今天做什么，直接打开[当周指南](README.md)。这页用来解决“没听懂找谁讲”“想读真实代码从哪进”“还有时间可以学什么”。**优先级是针对这套 12 周计划的建议。** 每周主课已经配好，下面的同主题资源可以替换或选读，无需累加。

课程和资料下方的[知识标签](topics.md)标出在本计划里最值得关注的内容。点开具体的词，可以从资料回到相关课次。

**[昇腾训推实战](Ascend.md)**　不知道该先看模型、框架还是设备时，从[单步差异](Ascend.md#align)开始。跟着 [TorchNPU](https://github.com/Ascend/pytorch)、[MindSpeed LLM](https://github.com/Ascend/MindSpeed-LLM)、[vLLM Ascend](https://github.com/vllm-project/vllm-ascend) 和 [LMCache 的昇腾设备说明](https://docs.lmcache.ai/platform/devices/npu/index.html)查调用链。查性能用 [EvalScope](https://evalscope.readthedocs.io/zh-cn/latest/user_guides/stress_test/quick_start.html) 记录客户端指标，配合 [MindStudio Insight](https://github.com/Ascend/msinsight) 对齐算子与通信。章节内另附固定版本的关键行。

**[前沿系统精读](Frontier.md)**　用 20 分钟追一张架构图、一个关键函数和一组对照。可从[训练中的专家通信](Frontier.md#moe)、[强化学习的慢题](Frontier.md#roll)或[分离部署](Frontier.md#pd)开始。

## 小模型训练与本机部署

[Qwen 小模型实战](Qwen.md)有四周练习和逐题实测。先按 [Qwen 模型卡](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct)读聊天模板，再用 [Hugging Face Smol Course](https://huggingface.co/learn/smol-course/en/unit1/3)看监督数据如何拼接。框架部分选读 [PEFT 的 LoRA](https://huggingface.co/docs/peft/v0.20.0/en/package_reference/lora)、[TRL 的 RLOO](https://huggingface.co/docs/trl/en/rloo_trainer) 和 [DPO](https://huggingface.co/docs/trl/en/dpo_trainer)。本课用 PyTorch 明写目标函数，方便跟踪采样分布、奖励和更新。

## DeepSeek 的推理框架

从 [DeepInfer 专题](DeepInfer.md) 跟踪一条请求，再用[官方离线入口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L32-L60)和[生产部署问答](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md)分清代码覆盖范围。先看[中文源码课的请求路径](https://www.bilibili.com/video/BV1214q6nE1m/?t=2603)，需要完整架构背景再看 [vLLM 社区分享](https://www.bilibili.com/video/BV1cgHP6BEp1/)。视频使用旧版源码。[窗口](DeepInfer.md#watch3900)、[异步时序](DeepInfer.md#watch3291)和[采样](DeepInfer.md#watch5744)请用专题中的行号对照。

## 先认准这几位老师

| 课程与年份 | 在这里学什么 | 推荐打开方式 |
|---|---|---|
| [Karpathy · Neural Networks: Zero to Hero](https://karpathy.ai/zero-to-hero.html)<br>[下一词预测](topics.md#next) · [反向传播](topics.md#autograd) | W01–03、06、07。跟着建模型、调训练循环、改精度、上 DDP，代码与视频能互相定位。 | [写 GPT](https://www.youtube.com/watch?v=kCc8FmEb1nY&t=472s) 和 [复现 GPT-2](https://www.youtube.com/watch?v=l8pRSuU81PU&t=2750s) 按区间看。旧模型适合练实现，后续架构另看 CS336。 |
| [Stanford CS336 · 2026 春](https://cs336.stanford.edu/)<br>[预训练](topics.md#pretrain) · [集合通信](topics.md#collective) | 系统主线。资源估算、数据与后训练、并行、推理都能放回同一张图。 | [录像列表](https://www.youtube.com/playlist?list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · [可执行讲义和 PDF](https://github.com/stanford-cs336/lectures)。按本计划挑讲，完整作业工作量另计。 |
| [李宏毅 · 台大 2025 秋](https://speech.ee.ntu.edu.tw/~hylee/GenAI-ML/2025-fall.php) 和 [2026 春](https://speech.ee.ntu.edu.tw/~hylee/ml/2026-spring.php)<br>[FlashAttention](topics.md#flash) · [KV Cache](topics.md#kv) | 中文建立直觉。W01 用第 3 讲，W06、09 分别处理 Flash Attention、KV Cache。 | [解剖模型](https://www.youtube.com/watch?v=8iFvM7WUUs8) · [Flash](https://www.youtube.com/watch?v=vXb2QYOUzl4) · [KV](https://www.youtube.com/watch?v=fDQaadKysSA)。后训练没听懂时，换[学习历程](https://www.youtube.com/watch?v=YJoegm7kiUM)。 |
| [CMU 15-442 · 2026 春](https://mlsyscourse.org/schedule)<br>[反向传播](topics.md#autograd) · [CUDA 线程块](topics.md#cuda) | W01、02、05、06、09。框架分层、自动微分、CUDA 分块、attention。 | [CMU 官方发布页](https://www.cs.cmu.edu/learn/) · [ML Systems 录像](https://www.youtube.com/playlist?list=PLSH_5v_OOfP8)。本计划只用确认已发布的讲次。 |
| [MIT 6.5940 · 2026 秋](https://hanlab.mit.edu/courses/2026-fall-65940)<br>[DDP](topics.md#ddp) · [低比特量化](topics.md#quant) | W07、10、11。补分布式训练、量化、部署和长上下文。 | [MIT HAN Lab 录像](https://www.youtube.com/playlist?list=PLH7PIPKvCm38)。列表按新到旧展示，按主题找讲。分布式 II 在网页排 L22，视频标题沿用 L19 Part II，以主题和视频 ID 为准。 |
| [vLLM V1 Office Hours](https://www.youtube.com/watch?v=jmzIvQZCLZM) 和 [CNCF 2026 推理专题](https://www.youtube.com/playlist?list=PLY3atWMmCSOg)<br>[推理引擎](topics.md#engine) · [可观测性](topics.md#monitor) | W11–12。调度、KV 管理、部署、监控、扩缩容。 | 先画引擎内部，再画集群外部。录像里的旧参数、产品性能与推荐配置只适用于其展示环境，[当前架构请查官方文档](https://docs.vllm.ai/en/stable/design/arch_overview/)。 |
| [CMU 17-645 · 2026 秋](https://www.youtube.com/playlist?list=PLDOc_XHH9ABE)<br>[模型部署](topics.md#deploy) · [HTTP 服务](topics.md#http) | W12。[L7 模型部署](https://www.youtube.com/watch?v=8uRqwXK568o) 补模型版本、服务化与运维。 | 对照自己做过的 API，找出模型卷、服务进程、健康检查和发布回滚分别归谁负责。 |

### 听不懂时换一条路径

- **张量、梯度卡住**　从[李沐中文课表](https://courses.d2l.ai/zh-v2/) 找 3 月 21 日的[自动求导](https://www.bilibili.com/video/BV1KA411N7Px)和 3 月 28 日的[损失函数](https://www.bilibili.com/video/BV1K64y1Q7wu?p=2)，再回到 W02。课程配[中文教材](https://zh-v2.d2l.ai/)。
- **看不懂注意力维度**　换成 8 月 14 日的[自注意力与位置编码](https://www.bilibili.com/video/BV19o4y1m7mo/)和 [Transformer](https://www.bilibili.com/video/BV1Kq4y1H7FL/)。复听时只跟一条序列，忽略 batch 轴。
- **GPU 或通信太抽象**　选[李沐 CPU/GPU](https://www.bilibili.com/video/BV1TU4y1j7Wd/)或[分布式训练](https://www.bilibili.com/video/BV1jU4y1G7iu)。更深入的英文讲解用 [Stanford CS149 L7](https://www.youtube.com/watch?v=qQTDF0CBoxE) 和 [GPU MODE 第 3 讲的 notebook](https://github.com/gpu-mode/lectures/tree/main/lecture_003)。
- **后训练术语太密**　先用[李宏毅第 7 讲](https://www.youtube.com/watch?v=YJoegm7kiUM)串一次时间顺序，再用 [MIT 后训练](https://www.youtube.com/watch?v=hd2vvVN4EO8)补方法。中文替换课长近两小时，可以分两次看，等时替换原来的精听。
- **YouTube 无法播放**　先用上面哔哩哔哩链接或[李沐课表](https://courses.d2l.ai/zh-v2/)补共通知识，配对应周的本机实验。系统专题可用[中文《模型之下》](https://github.com/datawhalechina/hugging-infra)和[微软《人工智能系统》](https://github.com/microsoft/AI-System/blob/main/Textbook/README.md)查缺。主题重合，授课内容与讲次各自独立。

## GitHub 源码导读

**只跟一条调用路径。** 先写要找的变量，在仓库内搜索下表的函数。15 分钟到就停，在笔记写下输入、输出和仍不懂的一点。入门先选前四项。大仓库用浏览器即可，硬件不匹配时无需完整安装。

| 仓库 | 适用周与第一站 | 读到哪就停 |
|---|---|---|
| [karpathy/ng-video-lecture](https://github.com/karpathy/ng-video-lecture)<br>[下一词预测](topics.md#next) · [自注意力](topics.md#attention) | W01–02　[gpt.py](https://github.com/karpathy/ng-video-lecture/blob/master/gpt.py) | 对照 `get_batch`、`Head.forward`、`generate`。指出训练目标移位与生成取最后一行的位置。 |
| [karpathy/build-nanogpt](https://github.com/karpathy/build-nanogpt)<br>[优化器](topics.md#optim) · [DDP](topics.md#ddp) | W02–03、07　[train_gpt2.py](https://github.com/karpathy/build-nanogpt/blob/master/train_gpt2.py) | 按视频进度读训练循环，圈出学习率、梯度累积与 DDP 同步。 |
| [karpathy/nanochat](https://github.com/karpathy/nanochat)<br>[监督微调](topics.md#sft) · [Decode](topics.md#decode) | W03–04、09　[预训练](https://github.com/karpathy/nanochat/blob/master/scripts/base_train.py) → [SFT](https://github.com/karpathy/nanochat/blob/master/scripts/chat_sft.py) → [推理](https://github.com/karpathy/nanochat/blob/master/nanochat/engine.py) | 回答不同阶段用什么数据、哪一层管理缓存。作者在 [nanoGPT](https://github.com/karpathy/nanoGPT) 首页引导读者转向 nanochat，旧仓库适合配旧视频。 |
| [Datawhale · hugging-infra](https://github.com/datawhalechina/hugging-infra)<br>[CUDA 线程块](topics.md#cuda) · [矩阵分块](topics.md#tile) | W01–11　[中文导读](https://hugging-infra.datawhale.cc/) | 先做 Part 02 一道 PyTorch 练习，卡在访存时回 Part 01，拿到合适 GPU 再做 Part 03/04。 |
| [Hugging Face PEFT](https://github.com/huggingface/peft) 和 [TRL](https://github.com/huggingface/trl)<br>[LoRA](topics.md#lora) · [DPO](topics.md#dpo) | W04　[LoRA](https://github.com/huggingface/peft/blob/main/src/peft/tuners/lora/layer.py) · [SFT](https://github.com/huggingface/trl/blob/main/trl/trainer/sft_trainer.py) · [DPO](https://github.com/huggingface/trl/blob/main/trl/trainer/dpo_trainer.py) · [GRPO](https://github.com/huggingface/trl/blob/main/trl/trainer/grpo_trainer.py) | 先找哪些权重训练，再看监督样本、偏好对、同题多次采样怎样进入 loss。挑一个 trainer 即可。 |
| [verl-project/verl](https://github.com/verl-project/verl)<br>[GRPO](topics.md#grpo) · [在线采样](topics.md#rollout) | W04 拓展　[GRPO 示例目录](https://github.com/verl-project/verl/tree/main/examples/grpo_trainer) · [训练入口](https://github.com/verl-project/verl/blob/main/verl/trainer/main_ppo.py) | 从 `run_ppo` 和 `TaskRunnerV1` 区分 rollout、奖励和更新。适合读配置，完整分布式训练单独安排。 |
| [NVIDIA/cuda-samples](https://github.com/NVIDIA/cuda-samples) 与 [Triton](https://github.com/triton-lang/triton)<br>[CUDA 线程块](topics.md#cuda) · [在线 softmax](topics.md#softmax) | W05–06　[CUDA Add](https://github.com/NVIDIA/cuda-samples/blob/master/cpp/0_Introduction/vectorAdd/vectorAdd.cu) → [Triton Add](https://github.com/triton-lang/triton/blob/main/python/tutorials/01-vector-add.py) → [Fused Softmax](https://github.com/triton-lang/triton/blob/main/python/tutorials/02-fused-softmax.py) | 对照一行索引、一个 mask、一次全局内存读写，先验证边界，再计时。 |
| [PyTorch examples](https://github.com/pytorch/examples/blob/main/distributed/ddp/README.md) 和 [TorchTitan](https://github.com/pytorch/torchtitan)<br>[DDP](topics.md#ddp) · [断点恢复](topics.md#resume) | W03、07　[DDP 小例](https://github.com/pytorch/examples/blob/main/distributed/ddp/example.py) → [Trainer](https://github.com/pytorch/torchtitan/blob/main/torchtitan/trainer.py) | 追 `train`、`train_step`、`load_checkpoint` 和 `save_checkpoint`。只需回答下一步恢复需要哪些状态。 |
| [NVIDIA/Megatron-LM](https://github.com/NVIDIA/Megatron-LM)<br>[张量并行](topics.md#tp) · [专家并行](topics.md#ep) | W08　[并行指南](https://github.com/NVIDIA/Megatron-LM/blob/main/docs/user-guide/parallelism-guide.md) → [专家分发](https://github.com/NVIDIA/Megatron-LM/blob/main/megatron/core/transformer/moe/token_dispatcher.py) | 找到 TP、PP、EP 分片对象，以及 `token_dispatch` 与合并之间的一次通信。 |
| [MLX-LM](https://github.com/ml-explore/mlx-lm) 与 [llama.cpp](https://github.com/ggml-org/llama.cpp)<br>[Decode](topics.md#decode) · [低比特量化](topics.md#quant) | W09–10 拓展　[MLX 生成](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/generate.py) · [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md) | Apple Silicon 本地推理选一条即可。对照输入处理和 token 生成的计量方式，同一张表保留模型、量化格式和后端。 |
| [GeeeekExplorer/nano-vllm](https://github.com/GeeeekExplorer/nano-vllm)<br>[推理引擎](topics.md#engine) · [连续批处理](topics.md#batch) | W11　[LLMEngine.step](https://github.com/GeeeekExplorer/nano-vllm/blob/main/nanovllm/engine/llm_engine.py) → [Scheduler](https://github.com/GeeeekExplorer/nano-vllm/blob/main/nanovllm/engine/scheduler.py) → [BlockManager](https://github.com/GeeeekExplorer/nano-vllm/blob/main/nanovllm/engine/block_manager.py) | 第一次读引擎先读这个简化实现。画一个请求入队、获得块和释放块的三步图。 |
| [vllm-project/vllm](https://github.com/vllm-project/vllm)<br>[连续批处理](topics.md#batch) · [KV Cache](topics.md#kv) | W11–12　[Engine Core](https://github.com/vllm-project/vllm/blob/main/vllm/v1/engine/core.py) → [schedule](https://github.com/vllm-project/vllm/blob/main/vllm/v1/core/sched/scheduler.py) → [KVCacheManager](https://github.com/vllm-project/vllm/blob/main/vllm/v1/core/kv_cache_manager.py) | 记录 token 预算、命中块、空间不足时的动作。用当前实现校正简化模型。 |
| [SGLang](https://github.com/sgl-project/sglang)<br>[前缀缓存](topics.md#prefix) · [分页缓存](topics.md#paged) | W11 拓展　[缓存模块分层](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/mem_cache/README.md) → [RadixCache](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/mem_cache/radix_cache.py) | 追一次前缀匹配和缓存淘汰。把树状索引与底层 KV 存储分开画。 |
| [vLLM Production Stack](https://github.com/vllm-project/production-stack/blob/main/tutorials/README.md) 与 [llm-d](https://github.com/llm-d/llm-d)<br>[模型部署](topics.md#deploy) · [自动扩缩容](topics.md#autoscale) | W12　先看最小 Helm 配置和持久卷，再看[运维说明](https://llm-d.ai/docs/operations) | 在架构图圈出设备分配、模型加载、路由、就绪检查与扩容。没有集群时只做静态设计。 |

## 教材当作查字典

**[《动手学深度学习》与 12 周对照](notebooks/README.md)**　先看视频，卡在一个细节时再查对应段落。比如先读[自回归目标](https://zh.d2l.ai/chapter_transformers/gpt.html#sec-gpt-objective)，再回到[第 1 周的等号位置](index.html#w01-figure)试一次。想弄清每轮生成的代价，先用[第 9 周图解](index.html#w09-figure)数缓存位置，再读[带缓存的前向传播](https://zh.d2l.ai/chapter_transformers/kv-cache.html#sec-kv-cache-cached-forward)。章节锚点核对日期为 2026-12-30。

| 遇到的问题 | 只查对应小节 |
|---|---|
| tokenizer、数据集、模型接口是什么关系<br>[分词](topics.md#tokens) · [张量形状](topics.md#shape) | [Hugging Face LLM Course 中文版](https://huggingface.co/learn/llm-course/zh-CN/chapter1/1) 从第 1 章开始，按需看第 2、6 章。 |
| 想按一本书把完整训练再写一次<br>[自注意力](topics.md#attention) · [优化器](topics.md#optim) | Sebastian Raschka 的 [Build a Large Language Model (From Scratch) 配套仓库](https://github.com/rasbt/LLMs-from-scratch)。第 3 章 attention，第 5 章预训练，第 7 章指令微调。仓库提供配套代码。 |
| 想知道一台机器被算力、带宽还是通信拖慢<br>[算术强度](topics.md#intensity) · [显存估算](topics.md#memory) | [How To Scale Your Model](https://jax-ml.github.io/scaling-book/) 的 [1 Roofline](https://jax-ml.github.io/scaling-book/roofline)、[5 Training](https://jax-ml.github.io/scaling-book/training)、[7 Inference](https://jax-ml.github.io/scaling-book/inference)、[12 GPUs](https://jax-ml.github.io/scaling-book/gpus)。算例中的 TPU/JAX 条件需单独标注。 |
| 希望看到并行维度或显存的动态图解<br>[张量并行](topics.md#tp) · [FSDP](topics.md#fsdp) | [Hugging Face Ultra-Scale Playbook](https://huggingface.co/spaces/nanotron/ultrascale-playbook)，先查 DP、TP、PP，遇到分片问题再查 ZeRO。 |
| 想用中文理清系统分层<br>[系统分层](topics.md#stack) · [推理引擎](topics.md#engine) | 微软[《人工智能系统》](https://github.com/microsoft/AI-System/blob/main/Textbook/README.md)第 5–8 章，分别查编译、分布式、集群调度和推理。对照当下工具时用官方文档补版本差异。 |
| 不清楚一台服务器如何扩成机群<br>[模型部署](topics.md#deploy) · [可观测性](topics.md#monitor) | [Machine Learning Systems 第二卷读书卡](https://mlsysbook.ai/vol2/backmatter/studysheets.html)，查计算基础设施、存储、集群编排与规模化服务。 |
| 想回到一门正式课程做大作业<br>[预训练](topics.md#pretrain) · [监督微调](topics.md#sft) | [CS336 A1 基础](https://github.com/stanford-cs336/assignment1-basics) · [A2 系统](https://github.com/stanford-cs336/assignment2-systems) · [A4 数据](https://github.com/stanford-cs336/assignment4-data) · [A5 对齐](https://github.com/stanford-cs336/assignment5-alignment)。每次挑一题，先读[课程自学与协作说明](https://cs336.stanford.edu/)。本包的独立题是自拟练习。 |

## 用六篇论文练习追问

每次只花 15–25 分钟。先看报告或摘要，接着只查一张系统图和一张评测表。用“替代了什么基准、代价转移到哪里、我手上的实验能验证哪一点”三句收尾。下表链接指向公开会议页。

| 搭配 | 会议与主题 | 带着一个问题看 |
|---|---|---|
| W04<br>[在线采样](topics.md#rollout) · [异步调度](topics.md#async) | [OSDI · Weave](https://www.usenix.org/conference/osdi26/presentation/wu-tianyuan) | 采样与更新的空闲时间能被谁利用？ |
| W06<br>[FlashAttention](topics.md#flash) · [矩阵分块](topics.md#tile) | [MLSys · FlashAttention-4](https://proceedings.mlsys.org/paper_files/paper/2026/hash/ae8b0b5838ba510daff1198474e7b984-Abstract-Conference.html) · [图解与实验](Frontier.md#fa4) | 哪种计算能力增长得更快，为什么需要改流水？ |
| W07<br>[FSDP](topics.md#fsdp) · [集合通信](topics.md#collective) | [MLSys · veScale-FSDP](https://proceedings.mlsys.org/paper_files/paper/2026/hash/d5cd70b708f726737e2ebace18c3f71b-Abstract-Conference.html) · [图解与实验](Frontier.md#fsdp) | 分片粒度和通信重叠各自影响什么？ |
| W09<br>[前缀缓存](topics.md#prefix) · [长上下文](topics.md#context) | [MLSys · ContextPilot](https://proceedings.mlsys.org/paper_files/paper/2026/hash/b0131b6ee02a00b03fc3320176fec8f5-Abstract-Conference.html) · [图解与实验](Frontier.md#rag) | 页面里哪些输入可复用，前缀不完全相同怎么办？ |
| W11<br>[连续批处理](topics.md#batch) · [推理引擎](topics.md#engine) | [NSDI · FastServe](https://www.usenix.org/conference/nsdi26/presentation/wu-bingyang) · [会议视频](https://www.youtube.com/watch?v=DLDwwYnojKw) | 从整请求等待改为逐轮抢占，需要付出什么代价？ |
| W12<br>[TTFT](topics.md#ttft) · [可观测性](topics.md#monitor) | [NSDI · JITServe](https://www.usenix.org/conference/nsdi26/presentation/zhang-wei) · [会议视频](https://www.youtube.com/watch?v=2wSboHoW2H4) | 输入信息不精确时，怎样定义和判断请求达标？ |

## 资料筛选和限制

主课资料核验于 2026-12-24。优先找授课方课程表、发布者播放列表、作者代码仓库、框架官方说明和会议页。按课堂能否直接观看、能否定位到具体函数或章节、是否能在当前设备练习、是否补足训练与推理之间的知识来选，没有用 GitHub 星数排名。

- 主视频按 Stanford Online、CMU CS Learn、MIT HAN Lab、李宏毅、Karpathy、CNCF 和 Neural Magic 的公开播放列表或发布页逐一匹配标题、视频 ID 与时长。长视频的分段以作者章节或本计划选段为准，时间码跳到起点，结尾请自行暂停。没有逐段完整试听。字幕、地区和登录要求可能变化。
- [Qwen 专题](Qwen.md)于 2026-12-28 核对官方模型与课程章节。基线和训练样例在 CPU 上实跑，未购买云端实例。

- [DeepInfer 专题](DeepInfer.md)于 2026-12-27 按作者的章节目录复查了九段时间范围，每段核对一处暂停画面。示例输出由教学脚本复算，硬件分支未实测。
- 中文 B 站备用视频通过[李沐官网课表](https://courses.d2l.ai/zh-v2/)的链接核对。自动访问 B 站返回 412，未独立确认播放状态。必看片段均不依赖 B 站。
- 源码以核验时的公开分支为准。教程解释概念，具体参数和行为请对照当前安装版本的帮助。源码导读中的 GitHub 项目链接通常指向活动分支，若某文件移动，可回到该仓库搜索上表的类或方法名。这个计划没有对不同项目做速度排名。
- 上表 6 篇用于快速选读，均核对过会议页题名与本地笔记。Semantic Scholar 请求受限，改用 USENIX 和 MLSys 会议页复核。阅读问题由 AI 辅助设计，不代表论文的实测结论。
- [前沿系统精读](Frontier.md)于 2026-12-29 对照会议论文与公开源码核对。六讲中有三篇也在上表，无需重复阅读。精读的上游链接固定到具体提交和行号。生产部署、研究原型和同类实现分别说明。
- 选课、周安排和练习由 AI 辅助整理，本包不含论文、模型权重和课程视频。自拟小模型结果见[运行样例](examples/README.md)。

[开始学习](weeks/01.md) · [返回总指南](README.md)
