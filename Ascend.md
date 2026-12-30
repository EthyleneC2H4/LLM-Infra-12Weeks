# 昇腾训推实战

[学习概览](README.md) · [交互实战](https://ethylenec2h4.github.io/token-to-cluster/#ascend) · [复算脚本](labs/ascend.py) · [全部记录](examples/ascend/cases.json)

先从固定输入对齐结果，再练习定位训练和推理瓶颈。初学按主课周次，已有基础按下方路线。每项替换当周一小时选修，只有 6 小时时照常完成 A–D。

- **推理性能**　[迁移](#align) → [压测](#measure) → [前缀复用](#reuse) → [分离部署](#split)。交付一张性能回归表和一个能被实测推翻的解释。
- **训练与后训练**　[迁移](#align) → [双卡训练](#train) → [采样与更新](#rollout)。交付两组梯度对照、慢进程定位和有效更新账本。
- **算子与通信**　[迁移](#align) → [尾块](#tile) → [双卡训练](#train) → [分离部署](#split)。交付边界用例、时间线和性能采集计划。
- **模型适配**　[迁移](#align) → [尾块](#tile) → [压测](#measure)。交付最小复现、版本清单与回归条件。

**选题方法**　初学时按周走。已有基础可按上面任一路线连做。每题 60 分钟，视频和回想 20 分钟、源码 10 分钟、复算 20 分钟、记录 10 分钟。长视频只看标出的片段。安装、下载权重和真机实验均为选做。

**环境**　七题的第一条命令只用 Python 3.10+ 标准库。先在[学习包根目录](index.html#labs-root)运行，不改个人文件。随附数据来自合成任务、CPU 实测与公式模拟。使用昇腾卡前读[真机清单](#hardware)。

<a name="align"></a>

## 01 · 换了设备，第一步 loss 就变了

**[训练优化](topics.md#training)**　[张量形状](topics.md#shape) · [交叉熵](topics.md#ce) · [数值误差](topics.md#error)

[昇腾 CANN · 昇腾计算架构 CANN，P2 全段 03:39](https://www.bilibili.com/video/BV1C94y1V7ZV/?p=2) · [PyTorch 模型迁移路径](https://www.hiascend.com/edu/growth/details/8bb5482e933c43e98237ac7cdb14d1dc)

**看完画三层**　上层是 PyTorch 模型或服务框架。训练时从 torch_npu 进入设备实现，推理时可从 vLLM Ascend 的平台插件找设备入口。下层再看 CANN 算子、运行时和 NPU。两条调用路径会交叉，一次请求不会依次经过所有框架。

**源码定位**　[平台如何声明 npu](https://github.com/vllm-project/vllm-ascend/blob/63b53bf31d6e08d15d3717c00078f87940a3b303/vllm_ascend/platform.py#L117-L141) · [MindSpeed LLM 精度对齐清单](https://github.com/Ascend/MindSpeed-LLM/blob/a5616020d705c50a784a290e209be31cb09a54b3/docs/zh/pytorch/develop/precision_issue.md?plain=1#L11-L31) · [本地训练一步](labs/ascend_device.py#L36)。固定 8 行输入、标签、初始权重和 FP32。先比较每个位置的分数 logits，再比 loss、梯度和更新后的参数。找到第一处差异就缩小检查范围。

~~~bash
python3 labs/ascend.py align
~~~

[复算函数](labs/ascend.py#L28) · [单进程原始差值](examples/ascend/device.json) · [第 2 周训练](index.html#w02-C) · [第 5 周资源估算](index.html#w05-C)

<details>
<summary>亲手复现与验收</summary>

装好[主课 PyTorch 环境](index.html#labs-start)，运行下面的对照。第 2 组只循环移动标签，第 3 组只颠倒特征列顺序。把误差首次出现的字段写下来。特征列调换后形状没变，不能靠 shape 校验发现。

~~~bash
python3 labs/ascend_device.py
python3 labs/ascend_device.py --profile
~~~

第二条另采一轮，查看本地 `results/ascend/rank0/`。先分清模型算子和主机调用。采集本身有开销，性能结论要用关闭采集后的多次测量。迁移真实模型还要固定 tokenizer、模板、padding、mask、随机状态、优化器和精度策略。这里的 1e−4 只用于这个小例子。

</details>

<a name="measure"></a>

## 02 · 并发升高后，首枚为什么慢了

**[部署与服务](topics.md#serving)**　[TTFT](topics.md#ttft) · [TPOT](topics.md#tpot) · [请求排队](topics.md#queue)

[CNCF · 推理可观测性，先看 00:00–15:00](https://www.youtube.com/watch?v=TFCx-CixBAM) · [回到片段题](index.html#w12-v4)

**画出边界**　客户端发出请求，到第一枚有内容的词元到达是 TTFT。再用末枚与首枚的时间差除以后续间隔数，得到每请求的 TPOT。只有一枚输出时没有解码间隔，保留 TTFT，TPOT 记为缺失。角色事件和流结束标记都不算词元。

**源码定位**　[客户端时间戳](labs/service.py#L86) · [EvalScope 的指标定义](https://github.com/modelscope/evalscope/blob/9b617b621d68828bd308206d2f5ab9f5ab81c414/docs/zh/user_guides/stress_test/quick_start.md?plain=1#L160-L173) · [多轮解码速率](https://github.com/modelscope/evalscope/blob/9b617b621d68828bd308206d2f5ab9f5ab81c414/evalscope/perf/utils/trace_metrics.py#L92-L112)。检查单轮 TPOT 与多轮 trace 的 decode TPS 怎样处理无有效间隔的请求。所链版本的后者在没有样本时返回 0，与本课的缺失口径分开报告。

~~~bash
python3 labs/ascend.py measure
~~~

[逐条判定](labs/ascend.py#L92) · [并发 4 的 P99 请求](examples/w12/w12-cached-raw.csv#L261) · [测量窗口](examples/w12/w12-cached-summary.csv) · [第 12 周实验](index.html#w12-C)

<details>
<summary>复算达标吞吐，检查第 191 条</summary>

固定 64 枚输入与 5 枚输出，合并三轮各 64 个串行 CPU 服务请求。这里只切换单个请求内部的 KV 复用。每请求同时满足 TTFT ≤ 6 ms、TPOT ≤ 0.30 ms 才算达标。达标请求数除以三轮不重叠的实测窗口总和，单位为请求/秒。阈值是本课练习值。

~~~bash
python3 labs/ascend.py measure --ttft 5 --tpot 0.30
~~~

P99 用最近秩，排序后第 191 条是第二大值。并发 4 开缓存时找到第 2 轮请求 3，比较这条请求自己的排队与首枚耗时。两个独立的 P99 可能来自不同请求，不能相减作归因。192 条只够练习定位，做容量决策还要增加样本、重复实验并记录错误率。

</details>

<details>
<summary>用 EvalScope 实测本机 Qwen</summary>

先按 [Qwen 环境说明](Qwen.md#start) 准备模型。若两个环境已就绪，直接运行压测命令。给压测客户端单独建环境，保留训练环境的依赖。下面是 macOS 和 Linux 的命令，Windows 使用两个虚拟环境内对应的 Scripts 可执行文件。

~~~bash
python3.12 -m venv .venv-eval
.venv-eval/bin/python -m pip install "evalscope[perf]==1.16.0"
~~~

**压测命令**　测试时请关闭其他大负载。

~~~bash
.qwen-venv/bin/python labs/ascend_bench.py --evalscope .venv-eval/bin/evalscope
~~~

[服务与请求](labs/ascend_bench.py#L23) · [本机压测摘要](examples/ascend/evalscope.json) · [EvalScope 使用指南](https://evalscope.readthedocs.io/zh-cn/latest/user_guides/stress_test/quick_start.html)

工具会先完整跑完一次独立预热，再开始本组测量。服务只接收内置合成提示，串行执行 Qwen 贪心生成，用本机随机端口返回流式内容，命令结束即关闭。并发 1、2 各 6 次，先确认成功数，再看平均 TTFT 和 TPOT。服务端另记等锁时间和获得锁到选出首枚的时间。客户端与服务端计时边界不同，不能把剩余差值直接叫作网络耗时。这个服务没有跨请求缓存或连续批处理。不要用它的绝对数值对比上面的微型模型，原始结果留在 `results/ascend/evalscope/`。

</details>

<a name="reuse"></a>

## 03 · 缓存命中了，为什么反而更慢

**[推理与缓存](topics.md#inference)**　[KV Cache](topics.md#kv) · [前缀缓存](topics.md#prefix) · [Prefill](topics.md#prefill)

[昇腾 CANN · HIXL 与 Mooncake 的 KV 池化，先看 00:00–15:00](https://www.bilibili.com/video/BV12HVh6iE2t/) · [回看分块复用](index.html#w11-v2)

**画出三种路径**　逐枚生成时复用本请求的 KV。自动前缀缓存（APC）复用前面请求留在引擎内的匹配块。引擎之外还可以有主机缓存，需要额外查找与搬运。分清命中位置，才能决定要扣掉哪部分开销。

**源码定位**　[vLLM 查本地块](https://github.com/vllm-project/vllm/blob/49130c548905a096cc70e91a16de356e1ac4b834/vllm/v1/core/kv_cache_manager.py#L477-L519) → [LMCache 查询新增命中](https://github.com/LMCache/LMCache/blob/aab1cb871fcb5db8f9f1b60531e6ac4b47e4b6e8/lmcache/integration/vllm/lmcache_mp_connector.py#L1518-L1542) → [调度器合并计数](https://github.com/vllm-project/vllm/blob/49130c548905a096cc70e91a16de356e1ac4b834/vllm/v1/core/sched/scheduler.py#L1348-L1373)。看清本地和外部的词元数是否重复。查询暂未完成和确认命中 0 枚含义不同。[Ascend 方案的部署边界](https://github.com/vllm-project/vllm-ascend/blob/63b53bf31d6e08d15d3717c00078f87940a3b303/docs/source/user_guide/feature_guide/lmcache_deployment.md?plain=1#L18-L31)限定了这份示例的单机范围。HIXL/Mooncake 和 LMCache 是不同实现。

~~~bash
python3 labs/ascend.py reuse
~~~

[读回阈值](labs/ascend.py#L135) · [Qwen 实测记录](examples/ascend/qwen-prefix.json) · [第 9 周缓存位置](index.html#w09-figure) · [DeepInfer 窗口](DeepInfer.md#09) · [检索复用](Frontier.md#rag)

<details>
<summary>跑真实的两条请求，重新算临界带宽</summary>

[前缀比较](labs/ascend_prefix.py#L12)只数从第零位开始连续相同的词元。把同一份合成手册接到两个不同问题前，第二条共 381 枚，按示例的 16 枚一块可以复用 368 枚。只把开头的版本号从 A 改为 B，公共前缀降为 4 枚。真实引擎还要核对模型、适配器、位置及缓存命名空间。

~~~bash
.qwen-venv/bin/python labs/ascend_prefix.py
python3 labs/ascend.py reuse --bandwidth 32
~~~

在终端中想使用自己的重复测量时，可以把第一条命令的标准输出重定向到一个新的 JSON 文件，再用 `python3 labs/ascend.py reuse --trace 文件名.json` 复算。每次更换设备都要重测完整前向和后缀前向。

[实测代码](labs/ascend_prefix.py#L66)交替测五轮完整前向与后缀前向，检查最后位置的 logits 和 top-1。缓存已经就绪，未计首次建立成本。FP32 数据量 8.625 MiB。把它除以有效带宽，再加 1 ms 固定开销和后缀耗时，就是串行读回模型。没有实际搬运到远端。若全部前向与后缀前向的差值不够覆盖固定开销，再大的带宽也不划算。

**研究延伸**　读 [Strata · OSDI 2026](https://www.usenix.org/conference/osdi26/presentation/xie-zhiqiang) 的分层存储设计。固定到达率，比较短前缀和长前缀的 P99 TTFT 与达标吞吐。把本地命中、外部加载和重算分别计数，先验证正确性，再评价读回策略。

</details>

<a name="split"></a>

## 04 · 首枚很快，第二枚却要等

**[推理调度](topics.md#scheduling)**　[预填充与解码分离](topics.md#split) · [连续批处理](topics.md#batch) · [TPOT](topics.md#tpot)

[CNCF · Prefill 与 Decode 分离，先看 00:00–15:00](https://www.youtube.com/watch?v=XiALpGgNC20) · [回到片段题](index.html#w12-v3)

**画一条时间线**　把处理提示的阶段叫 P，把逐枚解码的阶段叫 D。本例约定 P 直接向客户端发首枚，D 等待 KV 到齐再继续生成。若系统统一由 D 对外返回，TTFT 的计时边界会改变。生产环境必须先确认首枚由谁发送。

**源码定位**　[连接器确定可用词元](https://github.com/vllm-project/vllm-ascend/blob/63b53bf31d6e08d15d3717c00078f87940a3b303/vllm_ascend/distributed/kv_transfer/kv_p2p/mooncake/connector.py#L145-L158) → [工作进程触发加载](https://github.com/vllm-project/vllm-ascend/blob/63b53bf31d6e08d15d3717c00078f87940a3b303/vllm_ascend/distributed/kv_transfer/kv_p2p/mooncake/connector.py#L258-L276)。再读 [vLLM Ascend 分离部署设计](https://docs.vllm.ai/projects/ascend/en/main/developer_guide/Design_Documents/disaggregated_prefill.html)，标记请求的路由、KV 搬运和等待位置。区分同一请求跨阶段传 KV 与上一题不同请求复用已有前缀。

~~~bash
python3 labs/ascend.py split
~~~

[事件递推](labs/ascend.py#L160) · [三组时间线](examples/ascend/cases.json) · [第 11 周调度](index.html#w11-C) · [分离部署配卡](Frontier.md#pd)

<details>
<summary>画出第 4 条请求，再设计一个反证</summary>

四条请求在 0 ms 到达。每条占用 P 8 ms。链路一次传一条，三组的单次传输耗时分别为 1、8 或 16 ms。D 一次服务一条，后续每枚 2 ms，共 4 枚。三个阶段可并行工作。第 3 组传输结束时刻依次为 24、40、56、72 ms。第四条首枚在 32 ms，第二枚在 74 ms。间隔 42 ms 中包含排队和计算，不能当成纯链路耗时。

**改一处**　把同样的四条请求改成每隔 16 ms 到一条，手算第四条的新间隔。若缩小排队后仍然慢，沿 KV 到齐、D 开算和再次发包三个时刻追查。[Mooncake · FAST 2025 原文和报告](https://www.usenix.org/conference/fast25/presentation/qin)

</details>

<a name="train"></a>

## 05 · AllReduce 很长，先查通信还是慢进程

**[并行与通信](topics.md#parallel)**　[集合通信](topics.md#collective) · [DDP](topics.md#ddp) · [有效词元加权](topics.md#weighting)

[昇腾 CANN · HCCL 定制开发概述，全段 15:17](https://www.bilibili.com/video/BV1pg57z6EHb/) · [集群问题定位实操，选看](https://www.bilibili.com/video/BV1ouBMYpEJC/)

**先画两个进程**　rank 是进程在通信组内的编号。AllReduce 让每个参与者拿到同一份规约结果。先保证它们按相同顺序进入相同的集合操作，核对张量形状、数据类型和设备，再看谁最后到达。通信区间有时包含等待。

**源码定位**　[torch_npu 的集合操作测试](https://github.com/Ascend/pytorch/blob/fd1a727b73bf926d6a7934e863038439432fd657/test/distributed/test_c10d_hccl.py#L34-L45) · [MindSpeed LLM 并行维度](https://github.com/Ascend/MindSpeed-LLM/blob/a5616020d705c50a784a290e209be31cb09a54b3/mindspeed_llm/core/parallel_state.py#L50-L76) · [选择采样步和 rank](https://github.com/Ascend/MindSpeed-LLM/blob/a5616020d705c50a784a290e209be31cb09a54b3/docs/zh/pytorch/tools/profiling.md?plain=1#L14-L30)。找出 DP 数据副本、TP 层内分片、PP 层间流水的边界。只在同一个通信组内比较同一轮调用。

~~~bash
python3 labs/ascend.py train
~~~

[两进程梯度权重](labs/ascend_device.py#L46) · [实测误差](examples/ascend/gloo.json) · [等待模型](labs/ascend.py#L188) · [第 7 周 DDP](index.html#w07-C) · [第 8 周并行](index.html#w08-C)

<details>
<summary>先对齐梯度，再看时间线</summary>

在装有 Gloo 的 [PyTorch 环境](index.html#labs-start)使用下面两条命令。单机回环端口如已占用，换一个空闲端口。每组结束后进程自动退出。

~~~bash
python3 -m torch.distributed.run --nproc-per-node=2 --master-addr=127.0.0.1 --master-port=29689 labs/ascend_device.py --split 2
python3 -m torch.distributed.run --nproc-per-node=2 --master-addr=127.0.0.1 --master-port=29689 labs/ascend_device.py --split 4
~~~

本例每行只有一个监督目标。对局部均值乘 2/8、6/8，再做 SUM，就能对齐全批梯度。真实序列训练按损失函数实际使用的分母换权重。主课 DDP 已经按进程平均，修正因子还要乘进程数，不能照搬手工 SUM。

**从两卡到八卡**　看 [MindSpeed LLM 的 TP、PP 配置](https://github.com/Ascend/MindSpeed-LLM/blob/a5616020d705c50a784a290e209be31cb09a54b3/docs/zh/pytorch/training/pretrain/mcore/pretrain.md?plain=1#L112-L134)。假设只有数据并行 DP、张量并行 TP、流水并行 PP，8 张卡组成 TP=2、PP=2 的分组，每个模型副本占 4 卡，DP=2。每个副本每个微批 2 条、累积 4 个微批，一次更新消费 2 × 2 × 4 = 16 条样本。把 TP 改为 4、PP 不变后，若要保持相同全局批量，须累积 8 个微批。对照吞吐时用全局有效词元数除以同一测量窗口，留意填充和重算。

计时部分是模拟。两进程分别在 5、11 ms 完成前置计算，假设全部到齐后通信 3 ms。早到进程看到的 9 ms 包括 6 ms 等待。真机要对齐各 rank 的数据准备、反向算子、通信开始和结束，检查通信是否与计算重叠。

</details>

<a name="tile"></a>

## 06 · Add 输出全对，为什么仍不能合入

**[GPU 与算子](topics.md#gpu)**　[矩阵分块](topics.md#tile) · [显存估算](topics.md#memory) · [性能剖析](topics.md#profile)

[昇腾 CANN · AddCustom 样例，P13 全段 07:16](https://www.bilibili.com/video/BV1C94y1V7ZV/?p=13) · [流水编程范式，P9 全段 18:30](https://www.bilibili.com/video/BV1C94y1V7ZV/?p=9)

**画出三步**　先看 AddCustom。输入从全局内存搬到本地缓冲区，再向量计算，最后写回有效范围。给长度 1,003 的向量每项加 1，在输出末尾预留 16 个哨兵。结果看起来正确时，还要确认哨兵没有被改写。

**源码定位**　[Ascend C 教学样例中的队列与 CopyIn、Compute、CopyOut](https://github.com/Ascend/samples/blob/fc2aea93e48be8f8cee51d0c6c1b13a08155f83a/cplusplus/level1_single_api/4_op_dev/6_ascendc_custom_op/kernel_invocation/Add_tile/add_custom.cpp#L38-L88) · [现行学习路径](https://www.hiascend.com/edu/growth/details/9614049b0d6044c28e291aea1d931a53?type=CANN)。旧版样例用于读流程，编译与搬运约束按所选芯片和 CANN 版本核对。

~~~bash
python3 labs/ascend.py tile
~~~

[尾块保护](labs/ascend.py#L208) · [第 5 周尾块](index.html#w05-C) · [第 6 周算子](index.html#w06-C) · [编译对照](labs/compile_demo.py)

<details>
<summary>补上边界用例，算一笔缓冲区账</summary>

本例假设每 16 个 FP16 元素一组。尾块的 107 个有效值需要 112 个局部位置。只在本地补齐，写回按有效数截断。预留区被改写可模拟错误，不会触及真实边界外的内存。双缓冲按两个输入、一个输出、每元素 2 字节估算，未计额外工作区与对齐开销。

~~~bash
python3 labs/ascend.py tile --length 1008
python3 labs/ascend.py tile --length 1009
~~~

验收至少覆盖整块、非整块但满足对齐、差一个元素三种情况。检查所有有效输出和保护区。若缩小分块，还要重新测调用次数、内存占用和稳定耗时。

**编译排障**　查看 [TorchAir 后端入口](https://github.com/Ascend/torchair/blob/e1118e8b0fc1b95190ab53b732c0872989550e20/docs/zh/ascend_ir/api/torchair/get_npu_backend.md?plain=1#L35-L52) 怎样把 NPU 编译后端交给 torch.compile。先用 [W06 编译实验](index.html#s06-more)区分首次调用与稳定耗时。设备上固定 dtype 与批量，先连续使用相同长度，再交替输入两种长度。如果只在首次出现新形状时变慢，记录重编译次数与算子跟踪，避免将一次性编译时间误认为每步计算开销。

</details>

<a name="rollout"></a>

## 07 · 采样更活跃，为什么验证结果没有更好

**[后训练](topics.md#post)**　[在线采样](topics.md#rollout) · [可验证奖励](topics.md#rlvr) · [长尾采样](topics.md#tailbatch)

[昇腾 CANN · Qwen3 长序列与 Agentic RL 实践，先看 00:00–15:00](https://www.bilibili.com/video/BV1QJvaBaEh3/) · [先修奖励练习](Qwen.md#4)

**把链路拆开**　生成候选、验算奖励、计算优势、更新参数、同步新权重。每个环节记录输入量、有效量和等待时间。视频给出系统背景，练习用 Qwen2.5 小模型的真实 RLOO 数据，算法和规模要分别说明。

**源码定位**　[奖励相同的组为何跳过](labs/qwen_practice/train.py#L122) · [verl 的旧策略版本管理](https://github.com/verl-project/verl/blob/be6529b29c719143df920c3779a75481583677f1/verl/trainer/ppo/v1/trainer_separate_async.py#L223-L246)。RLOO 用其余候选作基线，组内同分时每个优势都为零。异步 PPO 的旧策略维护是另一项系统问题。

~~~bash
python3 labs/ascend.py rollout
~~~

[重算更新数](labs/ascend.py#L249) · [温度 1.0](examples/qwen/longer/rl.json) · [1.6](examples/qwen/explore/rl.json) · [3.0](examples/qwen/hotter/rl.json) · [第 4 周](index.html#w04-C) · [长尾实验](Frontier.md#roll)

<details>
<summary>给一次权重同步加上版本账本</summary>

三组都从同一个 64 步 SFT 适配器出发，每组运行 12 步，每步采 6 个候选。对照跳过组数、每分钟实际更新数、开发集受限路由全对数。这批数据只有 16 条开发工单，不能据此选择生产采样温度。

异步练习另设三条采样记录，生成时版本依次为 7、8、9，更新时版本均为 10。若教学策略只接受落后至多两版的样本，保留哪两条？把采样版本、消费版本、等待时长和有效更新写进下一轮日志。[AReaL · NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/33c00862bfa29ac72ecf630a41e19352-Abstract-Conference.html)讨论异步训练与样本陈旧问题。假设的两版阈值只用于这道题。

</details>

<a name="hardware"></a>

### 真机前先确认环境

CPU 回放用于检查算法与数据口径。后续步骤适用于已有授权的 Linux 昇腾开发环境。先用一张卡完成单步精度检查，有两张同机可见卡后再验证 HCCL。没有设备可用时，做完本地测量、给出真机验证方案即可。不要把本例计时当作 NPU 性能。

**第一关 · 版本与可见性**　记录卡型、可见卡数、驱动与固件、CANN、Python、torch、torch_npu、服务框架和模型版本。根据 [TorchNPU 版本配套表](https://github.com/Ascend/pytorch) 与 [vLLM Ascend 安装说明](https://docs.vllm.ai/projects/ascend/en/main/getting_started/installation.html)选择成套环境。以下脚本不安装驱动，不改系统设置。请勿将 CPU 课的固定依赖直接覆盖到设备镜像。

~~~bash
npu-smi info
python3 -c "import torch, torch_npu; print(torch.__version__, torch_npu.__version__, torch.npu.is_available(), torch.npu.device_count())"
python3 labs/ascend_device.py --device npu
~~~

先看 `env.device` 是否为 npu，再检查 `same` 四处误差。若插件或卡不可用，命令会明确失败。固定样例超阈值时，先复核输入、精度和算子路径。两组故意扰动用于验证检查是否有效。

**第二关 · 双卡与采集**　确认有两张可见卡，每个本地进程使用各自的 LOCAL_RANK。下列命令只在单机运行，选用空闲端口。

~~~bash
python3 -m torch.distributed.run --nproc-per-node=2 --master-addr=127.0.0.1 --master-port=29689 labs/ascend_device.py --device npu --split 2
python3 -m torch.distributed.run --nproc-per-node=2 --master-addr=127.0.0.1 --master-port=29689 labs/ascend_device.py --device npu --split 2 --profile
~~~

第一条验证 `backend=hccl` 和 `weighted.grad`。第二条为每个进程另采一轮。打开 `results/ascend/rank0/` 和 `rank1/` 下本次 trace，选同一轮，比较进入集合通信前最后一个算子的结束位置、通信起止与后续消费者。可用 [MindStudio Insight](https://github.com/Ascend/msinsight) 对齐观察。同步计时要读懂 [synchronize 的边界](https://github.com/Ascend/pytorch/blob/fd1a727b73bf926d6a7934e863038439432fd657/torch_npu/npu/utils.py#L65-L73)，采集参数查 [torch_npu.profiler](https://github.com/Ascend/pytorch/blob/fd1a727b73bf926d6a7934e863038439432fd657/torch_npu/profiler/profiler.py#L315-L333) 和 [服务采集方案](https://github.com/vllm-project/vllm-ascend/blob/63b53bf31d6e08d15d3717c00078f87940a3b303/docs/source/developer_guide/performance_and_debug/service_profiling_guide.md?plain=1#L9-L27)。完整训练可继续看 [MindSpeed LLM 说明](https://github.com/Ascend/MindSpeed-LLM/blob/master/docs/zh/introduction.md)。

**第三关 · 从单机服务到集群**　先用 [vLLM Ascend Quick Start](https://docs.vllm.ai/projects/ascend/en/main/getting_started/quick_start.html) 的匹配版本跑通离线生成与在线服务。若使用 [MindIE](https://www.hiascend.com/cn/developer/software/mindie?activeTab=text)，沿用同一组输入和指标，重新确认端点、模板、流事件与缓存能力。课程的 Qwen2.5 CPU 样例与官方快速入门中的模型要分表记录。

已运行的本机服务若支持 OpenAI 聊天接口，可在安装 EvalScope 1.16.0 的独立环境运行以下连通性检查。先从本机服务查到实际模型 ID，确认服务地址和 chat 模板，再改示例变量。对外部署要另行处理鉴权与访问范围。

~~~bash
MODEL_ID="在这里填入已部署模型的 ID"
evalscope perf --model "$MODEL_ID" --url http://127.0.0.1:8000/v1/chat/completions --api openai --prompt "Write the integers 1 to 8." --stream --max-tokens 16 --parallel 1 --number 2
~~~

先检查请求成功、非空输出与服务端 usage。固定模型、长度分布、输出上限和到达方式，只改变一个条件。分别保留冷启动、预热、关闭采集后的多轮基线。要测前缀复用，使用两批合成请求，分别保持和改变开头，核对实际复用词元、加载时间、排队与回退。继续接入 [LMCache 的 NPU 支持矩阵](https://docs.lmcache.ai/platform/devices/npu/index.html) 时，先看卡型、KV 布局和版本限制，别把同机外部缓存与跨机 PD 搬运混成同一项。

### 一页交付记录

1. **复现条件**　版本、设备、输入和并发。注明 CPU 实测、模拟推演或 NPU 实测。
2. **正确性**　金标准、第一处分歧、容差和失败样本。没有通过就停止解释性能。
3. **唯一改动**　对照组与实验组各是什么？预期哪一个数改变？
4. **证据**　分母、单位、重复次数、一条原始记录。列出不能从这批数据推出的结论。
5. **下一步**　写出一条会推翻当前解释的观察、一次最小追加实验和回退条件。

只用公开模型及合成请求。真实工作中的请求、权重、环境日志和性能 trace 留在获准的环境中。不要将其提交到公开仓库。

技术入口按 2026-12-30 公开资料核对，源码链接固定到阅读时的提交。实际安装要按平台配套表选版本。手册和本地练习由 AI 辅助设计，实验口径见[样例说明](examples/README.md)。
