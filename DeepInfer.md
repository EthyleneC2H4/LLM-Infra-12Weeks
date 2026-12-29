# DeepInfer 源码实验室

[课程总览](README.md) · [DeepSeek 官方仓库](https://github.com/deepseek-ai/DeepInfer) · [部署问答](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md)

从一条请求出发，读懂 DeepSeek 的离线推理引擎。最后要能回答两个问题。请求在哪里被排进批次？报表上的吞吐量和用户实际收到的 token 有什么关系？

**第一次来**　先用 3 分钟[跑一个小例子](#start)，再用 5 分钟[追踪请求](#trace)，计入第一节的动手和读码时间。之后按[并行](#08) → [缓存](#09) → [精度](#10) → [调度](#11) → [压测](#12)走。每周学 8 小时就把最后 1 小时留给专题。只有 6–7 小时时，选 C 课标出的 15 分钟短线，完整实验留到以后。

**每节 60 分钟**　视频与回放 25 分钟、对照源码 15 分钟、动手 15 分钟、闭卷 5 分钟。九段合计 1 小时 25 分 09 秒。按问题重新排序，看到时间轴往回跳是正常的。到标注的画面手动暂停，读链接里的几行代码，预测后跑命令。看完本段余下部分，再进入下一段。

**资料版本**　[中文走读](https://www.bilibili.com/video/BV1214q6nE1m/)由逐梦苍穹AI 发布，页面标注含 AI 生成内容，使用[视频版 9bd9cf2](https://github.com/deepseek-ai/DeepInfer/commit/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9)。未标旧版的源码链接指向[课程版 cdd32f0](https://github.com/deepseek-ai/DeepInfer/commit/cdd32f0ce5827ccdb817745d961d27c5353ec61e)。播放器未跳转时按原片时间定位，到结束时间自行停下。[vLLM 社区分享](https://www.bilibili.com/video/BV1cgHP6BEp1/)可作补充，时间码不通用。

<a name="start"></a>

## 从这里开始

**[并行与通信](topics.md#parallel)**　[上下文并行](topics.md#cp) · [专家并行](topics.md#ep)

**第一次运行**　8 张卡，每 2 张合算一个上下文，能分几组？打开终端，进入解压或克隆得到的学习包根目录，能看到 `index.html` 和 `labs/` 即可。只需要 Python 标准库，以下命令已用 Python 3.12 验证。在本地交互指南里可以直接复制含路径的命令。

```bash
python3 labs/deepinfer_lab.py 08 --ep 8 --cp 2
```

`dp` 是分组数，`world_size` 是这里用到的设备总数。应当看到 4 组、共 8 张卡。[看分组怎么算 · topology](labs/deepinfer_lab.py) · [查看对应样例](examples/deepinfer/walkthrough.json)。五节课在 CPU 上即可完成，不下载权重。手边没有终端，也能先展开每段的核对区读随附输出。

**先认清范围**　这份代码可以把一批提示交给 DeepSeek-V4.1-Flash 离线生成。线上服务还需要独立的缓存服务、分阶段部署，以及把请求分给不同副本的负载均衡。第 12 周会用数据检验两者的差别。[发布范围](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L1-L44) · [线上架构](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L23-L54)

**下一步**　[用六步追一次请求](#trace)。默认点链接在 GitHub 读源码即可。想用本地编辑器，才需要下面的准备步骤。

<details id="deepinfer-source" class="di-setup">
<summary>准备官方源码 · 已有源码可跳过克隆</summary>

本机若已有 `upstream/DeepInfer`，用 `git -C upstream/DeepInfer rev-parse HEAD` 确认版本以 `cdd32f0` 开头，再运行下方的定位脚本。若是别的版本，可以保留原目录，直接用网页链接对照。新克隆的学习包不携带上游仓库。首次取源码时，在学习包根目录运行下面两行，把它放进已忽略的独立目录。只读源码无需拉取内核子模块。

```bash
git clone --no-checkout https://github.com/deepseek-ai/DeepInfer.git upstream/DeepInfer
git -C upstream/DeepInfer checkout --detach cdd32f0ce5827ccdb817745d961d27c5353ec61e
```

本地交互版的“源码打开方式”默认选 GitHub。标有旧版的链接始终留在 GitHub，以免打开同名文件的错误行号。若已检出固定版本并安装了 VS Code 或 Cursor，可切到对应编辑器打开官方文件。检查调用点时不导入上游包。源文件放在其他位置，可以给脚本传 `--repo` 和实际目录。

```bash
python3 labs/deepinfer_trace.py
```

在 macOS 或 Linux 的 Python 3.12 环境，还能直接查看上游两个入口的参数。下面只会打印帮助。去掉 `--help` 将进入另一条执行路径，可能触发大模型下载。

```bash
python3 upstream/DeepInfer/examples/offline_inference.py --help
python3 upstream/DeepInfer/examples/benchmark.py --help
```

**再跑一个上游单元测试。** 先创建独立环境，避免已有的同名 `examples` 包干扰导入。这个测试模拟设备选择，并在下载前截断，不能证明设备推理可用。[测试源码](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/tests/unit/test_model_path.py#L11-L22)

```bash
python3.12 -m venv .di-venv
.di-venv/bin/python -m pip install pytest==8.4.2
cd upstream/DeepInfer
../../.di-venv/bin/python -m pytest -q tests/unit/test_model_path.py
cd ../..
```

上游示例依赖 Unix 接口。Windows 用户可以在 WSL 中完成这一步。学习包内的五个计算实验和静态源码定位可以单独运行。

</details>

<a name="trace"></a>

## 跟着一个请求读源码

**[推理调度](topics.md#scheduling)**　[推理引擎](topics.md#engine) · [异步调度](topics.md#async)

假设输入是“天空是”，目标是生成下一个 token（模型一次处理的文字单位）。先把提示算一遍叫预填充（prefill），接着逐步生成叫解码（decode）。下文用 worker 指负责把计算交给设备的工作进程。按顺序读六个步骤，只追同一个 `request_id`。先猜它把什么交给下一步，再点文件名。运行时几步可以重叠。[本地定位脚本](labs/deepinfer_trace.py) · [12 个调用点](examples/deepinfer/trace.json)

1. [入口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L32-L60)　从 `create_llm` 找并行参数、批次上限和提示准备，再找 [llm.generate](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L92-L106)。观察最后交回给打印函数的对象。
2. [请求](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/entrypoints/llm.py#L122-L168)　`LLM.generate` 逐条调用 `_add_request`。已有 token ID 时可跳过文本编码。沿着 `request_id` 找到引擎的 [add_sequence](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/engine/llm_engine.py#L641-L657)。
3. [调度](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/engine/llm_engine.py#L889-L933)　引擎每轮向 `scheduler.schedule` 要序列元数据与调度输出。跳到 [C++ 调度器](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/csrc/engine/scheduler.hpp#L320-L380)，辨认 NORMAL 模式怎样选择 prefill 或 decode。
4. [执行](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/engine/llm_engine.py#L970-L994)　`_execute_model_async_step` 把调度结果交给 worker。追到 [execute_main_model](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L114-L143)，分清本轮输入和设备缓存。
5. [采样](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L145-L197)　异步路径会处理上一步的结果，再发起本轮采样并保存本轮状态。想想此时调用方拿到的是哪一步的输出。
6. [收尾](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/entrypoints/llm.py#L170-L197)　没有待调度请求时还有可能留着最后一轮输出。看 `flush_inflight_reqs`、复制输出和按请求 ID 汇总，再对照 [worker 如何清空状态](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L295-L304)。

<details>
<summary>深入执行层 · 分清 DeepEP、DeepGEMM 和 FlashMLA</summary>

沿着[非融合 MoE 分支](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L571-L619)逐行标注。先选专家，经 [DeepEP 分发和合并](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L463-L512)把数据送到对应专家再收回。中间的专家矩阵运算可进入 [DeepGEMM 分组矩阵乘](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L115-L143)。如果启用了 Mega MoE，入口会走另一条融合路径。

注意力是另一条路径。看看 [FlashMLA 的稀疏前向](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/attention_backend.py#L55-L74)与[使用 KV 的调用](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/attention_backend.py#L112-L132)。回到第 8 周的专家路由图，标出哪些箭头在搬运数据，哪些节点在计算。

</details>

**到这里就能开课**　说出谁选批次、谁发起前向、谁回收最后一轮。暂时答不出就看第 3、4、6 步。[进入第一节](#08)

<a name="08"></a>

## W08 · 一条请求用哪几张卡

**[并行与通信](topics.md#parallel)**　[专家并行](topics.md#ep) · [上下文并行](topics.md#cp) · [专家负载均衡](topics.md#balance)

**先想**　这里的专家是一组能独立处理部分 token 的网络参数。把同一段提示拆给两张卡，和把一个专家搬到另一张卡，各改变了什么？先用[请求图](#trace)分清“调度”负责选谁，“执行”负责怎么算。

<a name="watch2603"></a>

- [43:23–54:51 · 请求经过哪些组件](https://www.bilibili.com/video/BV1214q6nE1m/?t=2603)　[暂停 49:59](https://www.bilibili.com/video/BV1214q6nE1m/?t=2999)　开头还在总结模型，等画面切到请求流程。看到 GPU 两段工作之间的空隙，去读 [use_cuda_graph 的两个条件](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/model_runner.py#L74-L85)。<br>[推理引擎](topics.md#engine) · [CUDA Graph](topics.md#graphs)

CUDA Graph 可以把一组设备操作录下来重复提交，省去一部分逐个发起操作的开销。把它标在执行这一步。[PROMPT](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/engine/engine_type.py#L10-L12) 是专做提示预填充的引擎类型。`DEEPINFER_ENFORCE_EAGER` 表示强制逐步执行。

**预测**　没有强制逐步执行，但类型是 `PROMPT`。这时会为主模型创建 CUDA Graph 执行器吗？

**再看设备分组**　刚才看的是怎样向设备提交计算。回到同一请求的[离线入口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L8-L27)，这次看计算会分给几张卡。专家并行（EP）表示专家分布在几张卡上。上下文并行（CP）表示几张卡合算一个上下文。数据并行（DP）表示有几组分担请求。这里不传 DP，入口取 `max(EP // CP, 1)`。只改 CP，比较 [topology](labs/deepinfer_lab.py) 的 `dp` 和 `world_size`。

```bash
python3 labs/deepinfer_lab.py 08
python3 labs/deepinfer_lab.py 08 --ep 8 --cp 2
```

<details>
<summary>核对开关和设备组</summary>

`engine_type != PROMPT` 为假，`use_cuda_graph` 关闭。开关为真也只能说明允许走这条路径，不能据此断言一次执行加速了多少。

`dp` 从 8 变成 4，`world_size = DP × CP` 仍为 8。这 8 张卡既组成一个 EP 组，也能组成四个双卡 CP 组。把第 2 行的 `--cp 2` 改为 `--cp 3`，默认 DP 为 2，6 张卡无法组成完整的 8 路 EP 组，预期收到提示。[默认输出](examples/deepinfer/w08.json) · [压测入口的额外条件](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L71-L80) · [线上拓扑](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L43-L54)

</details>

<a name="watch4426"></a>

- [1:13:46–1:26:30 · 专家为什么要搬家](https://www.bilibili.com/video/BV1214q6nE1m/?t=4426)　[暂停 1:23:21](https://www.bilibili.com/video/BV1214q6nE1m/?t=5001)　找卡 0 从 `[E0,E1,E2]` 到 `[E5,E1,E4]` 的箭头。读 [先在本卡匹配](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/eplb/shuffle.py#L19-L28)，圈出原位不动的专家。<br>[专家负载均衡](topics.md#balance) · [专家并行](topics.md#ep)

这次换成两张卡的小例子。卡 1 原有 `[E3,E4,E5]`，每个专家只有一份。专家负载均衡（EPLB）根据[历史负载调整专家放置](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/eplb/policy.py#L55-L96)。先找原位，再找本卡其他槽，剩下的才[从别的卡接收](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/eplb/shuffle.py#L93-L112)。这里只看卡 0 要拿到的权重。

**预测**　把目标第一格的 E5 换成 E2，得到 `[E2,E1,E4]`。卡 0 还要跨卡接收谁？

**动手**　第一行重放画面，第二行只改一格。读 [placement](labs/deepinfer_lab.py)，按新槽位顺序写下 `keep`、`local_copy` 和 `from_rank1`，三个列表里填专家编号。

```bash
python3 labs/deepinfer_lab.py 08 --placement 5,1,4
python3 labs/deepinfer_lab.py 08 --placement 2,1,4
```

<details>
<summary>核对两次搬运</summary>

两次 `keep` 都是 E1。第一组要从卡 1 取 E5、E4。第二组 E2 从本卡第 3 格复制到第 1 格，只有 E4 跨卡。真实实现还要在多个副本之间选发送方。对照 [DeepEP 的分发与合并](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L463-L512)，那里传的是一批 token 的数据，本题搬的是专家权重。

</details>

**闭卷**　用同一组 8 张卡画出 EP=8、CP=2。再画两张卡的 E2 箭头，解释为什么改变了位置却没有增加跨卡接收量。[回到第 8 周](weeks/08.md)

<a name="09"></a>

## W09 · 缓存命中、推理窗口和预填充后缀

**[推理与缓存](topics.md#inference)**　[KV Cache](topics.md#kv) · [滑动窗口](topics.md#swa) · [YoCo](topics.md#yoco)

**先想**　见过的提示可以复用多少？生成新词时要留几个槽位？先处理后一个问题。滑动窗口注意力（SWA）只看近期位置，循环覆盖旧槽位。为了加快生成，可以先猜几枚 token 交给主模型验证。这些猜测叫草稿。草稿可能被拒绝，回退时还需要更早的状态。

<a name="watch3900"></a>

- [1:05:00–1:13:46 · 显存里的滑动窗口](https://www.bilibili.com/video/BV1214q6nE1m/?t=3900)　[暂停 1:11:28](https://www.bilibili.com/video/BV1214q6nE1m/?t=4288)　抄下 `128 + 6`。先把循环使用的槽位叫做推理环。从[推理环大小](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L90-L93)点进[回退余量](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/environ.py#L232-L235)，看乘以 3 的变量来自哪里。<br>[滑动窗口](topics.md#swa) · [KV Cache](topics.md#kv)

用官方模型配置里的[窗口 128](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/1bae0e1088993b9b82de08f59de5be5a34e42170/config.json#L59) 和[最大草稿宽度 5](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/1bae0e1088993b9b82de08f59de5be5a34e42170/config.json#L146)。引擎会[读出这个上限](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_config_loader.py#L8-L16)，[压测脚本把业务回退上限设为 1](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L165-L170)。`nextn` 代表本次最多提议几枚草稿，0 表示关闭。画一条标着 128 的线段，在右侧补出回退的长度。

**预测**　把 `nextn` 从 5 改为 1，模型不换。按课程固定版，推理环一共要几格？

**动手**　先只读 [swa_slots](labs/deepinfer_lab.py) 的 `video_slots` 和 `runtime_slots`。前者按视频版本算，后者按本课固定版算。第三行专门检查关闭草稿的分支。

```bash
python3 labs/deepinfer_lab.py 09 --nextn 5
python3 labs/deepinfer_lab.py 09 --nextn 1
python3 labs/deepinfer_lab.py 09 --nextn 0
```

<details>
<summary>核对两版推理环的大小</summary>

[旧版窗口](https://github.com/deepseek-ai/DeepInfer/blob/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9/deepinfer/worker/cache_engine.py#L88-L93)加上[旧版余量](https://github.com/deepseek-ai/DeepInfer/blob/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9/deepinfer/environ.py#L129-L132)，本例得到 `128 + max(1, nextn + 1)`，依次是 134、130、129。后两次是按旧公式推算的变式。

[课程版](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/environ.py#L232-L235)开启草稿时按模型最大宽度为两轮主模型和一轮草稿留位，`128 + max(1, 3 × 5 + 1) = 144`。所以前两次相同，关闭后是 129。这里只算推理环。另看[保存到缓存服务时的额外空间](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L96-L110)。

</details>

<a name="watch6224"></a>

- [1:43:44–1:51:47 · 哪些层能少算一段](https://www.bilibili.com/video/BV1214q6nE1m/?t=6224)　[暂停 1:48:31](https://www.bilibili.com/video/BV1214q6nE1m/?t=6511)　看到 YoCo 图中后面几层只画了末尾一段，先遮住数字。读 [KEEP_TOKENS 的下限](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/model_runner.py#L111-L120)，检查这里加的是哪种回退量。<br>[YoCo](topics.md#yoco) · [前缀缓存](topics.md#prefix)

预填充（prefill）先处理提示。YoCo 的后续层复用前面算出的键和值（KV）。这里只讨论启用截断时这些层保留的末尾查询。`compact` 会移除前面的查询，`mask` 仍计算全部查询，只限制可见范围。[两种模式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/environ.py#L207-L213)

**预测**　仍取窗口 128、业务回退上限 1。打开截断时，`KEEP_TOKENS` 至少取多少才满足这条检查？

**动手**　在[上组完整输出](examples/deepinfer/walkthrough.json)找 `video_min_keep` 和 `min_keep`。第三个字段 `keep_tokens` 模拟[只写 --yoco_clip 不给数值](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L36-L50)。再换到请求视角。总长 32,768 时只改未命中长度，按[前缀与批预算](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L82-L103)计算 [prefill](labs/deepinfer_lab.py) 的 `cached_tokens`。

```bash
python3 labs/deepinfer_lab.py 09
python3 labs/deepinfer_lab.py 09 --uncached 8192
```

<details>
<summary>核对三种长度，试试八格窗口</summary>

**为什么又看见 134？**　视频版的[后续层截断检查](https://github.com/deepseek-ai/DeepInfer/blob/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9/deepinfer/worker/model_runner.py#L104-L113)和推理环共用一个回退量。`nextn = 5` 时，上一幅图的 134 是环的槽数，这幅图的 `video_min_keep = 134` 是至少保留的末尾查询数。

课程版把这两件事分开。推理环有 144 个槽，YoCo 只要求 `min_keep = 128 + 1 = 129` 个查询。只传 `--yoco_clip` 时取 140，完全不传则默认关闭。

请求前缀按已缓存的 token 数计。`32,768 − 4,096 = 28,672`，第二次为 24,576。[默认输出](examples/deepinfer/w09.json)

若另试 `--cp 2 --batch 31`，批预算按 4 向下对齐到 28，这只限制一次批处理。命中前缀后还有查找、传输、排队与重算，平均命中率不能单独推出首个 token 到达的时间（TTFT）。[存储分层](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L163-L180) · [命中与重算](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L233-L245)

**把窗口缩成 3 格**　给 8 枚 token 编号 0–7，只保留末尾 5 个位置。这时查询 3 原本能看见 1、2、3，和保留区 3–7 取交集后只剩 3。再猜位置 2、4 和 7。用[八格样例](examples/deepinfer/yoco.json)核对。[官方可见范围公式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/yoco/yoco_equiv.py#L116-L119)

<details>
<summary>选做 · 用官方 Python 函数核对八格，无需 GPU</summary>

从学习包根目录运行[八格练习 visibility](labs/deepinfer_yoco.py)。每一行表示该位置可以读到哪些键。空列表表示没有可见位置。这里只比较可见范围，不包含引擎的实际计算和计时。

```bash
python3 labs/deepinfer_yoco.py
```

若已经按[准备说明](#start)把官方固定版检出到 `upstream/DeepInfer`，可在同一目录运行下面一行。它用 [SeqSpec](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/yoco/yoco_equiv.py#L56-L67) 描述整段提示，逐个调用 `_reference_visible`。应看到八个位置均一致。上游完整的 [mask-compact 测试](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/yoco/yoco_equiv.py#L374-L390)还需要设备和编译好的扩展。

```bash
python3 -S -m labs.deepinfer_yoco --official
```

</details>

</details>

**闭卷**　给 28,672、144、140 各写一个名词和单位。只改 `--uncached` 时，哪一个跟着变？[回到第 9 周](weeks/09.md)


<a name="10"></a>

## W10 · 一条 FP4 索引向量占多少字节

**[量化与存储](topics.md#precision)**　[FP4](topics.md#fp4) · [缩放因子](topics.md#scale) · [位打包](topics.md#packing)

**先想**　上一节数位置，这一节数一个位置占多少字节。索引器给缓存块打分，挑出值得注意力继续读取的候选块。决定“选哪块”和决定“存多大”分别要看哪里？

<a name="watch5190"></a>

- [1:26:30–1:35:44 · 算子与低精度](https://www.bilibili.com/video/BV1214q6nE1m/?t=5190)　[暂停 1:31:35](https://www.bilibili.com/video/BV1214q6nE1m/?t=5495)　在算子分工图上找到 DeepSelect。按 [topk 的导入](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/index_attn.py#L8-L18)找到[候选块选择](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/index_attn.py#L208-L223)，看它往 `output_idx` 写什么。<br>[FP4](topics.md#fp4) · [缩放因子](topics.md#scale)

刚才找到的是候选块的编号。用[模型里的 128 维索引](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/1bae0e1088993b9b82de08f59de5be5a34e42170/config.json#L123)做起点，打开[索引缓存的字节公式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L75-L82)，只读 `per_token_bytes`。1 字节有 8 位，FP4 的每个值用 4 位，每两个值装在 1 字节里。此外每 32 个值还共享一个 1 字节的缩放因子，读回时用它恢复数值的尺度。

**预测**　把练习向量从 128 维改到 160 维。连同缩放因子，一条要占多少字节？

**动手**　在 [storage](labs/deepinfer_lab.py) 中找到 `index_payload` 和 `index_scales`。先把这两项相加，再核对 `index_bytes`。用 160 维多出的一组检查自己的算法，最后用 256 维检验翻倍关系。这里只换算格式，不改模型。

```bash
python3 labs/deepinfer_lab.py 10
python3 labs/deepinfer_lab.py 10 --index-dim 160
python3 labs/deepinfer_lab.py 10 --index-dim 256
```

<details>
<summary>核对字节账本，回到视频里的五个库</summary>

`index_bytes = 维数 ÷ 2 + 维数 ÷ 32`。[128 维](examples/deepinfer/w10.json)是 64 + 4 = 68 B。160 维是 80 + 5 = 85 B。多一组只多了 16 + 1 = 17 B。256 维是 128 + 8 = 136 B。

[另外两种格式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L146-L157)没有跟着变。主缓存的 512 维 FP4 格式每 16 项一组，256 + 32 = 288 B。滑窗的 MXFP8 是 512 + 16 = 528 B。不同层会有不同的压缩、共享与窗口规则，不能直接把三项当成每枚输入 token 的总成本。[格式说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L267-L275)

回到视频，给每个库写一个动词。注意力路径里 [DeepSelect 选块](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/index_attn.py#L208-L223)、[FlashMLA 算注意力](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/attention_backend.py#L55-L74)。专家路径里 [DeepEP 传数据](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L463-L512)、[DeepGEMM 做分组矩阵乘](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L115-L143)。另一个例子是 [TileKernels 转换权重格式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/models/v4_modules/mlp.py#L65-L73)。

</details>

**闭卷**　有人说“160 维只占 80 B”。写出他漏掉的项。要从一条向量估算一条请求的总显存，还要知道哪些量？[回到第 10 周](weeks/10.md)

<a name="11"></a>

## W11 · 异步调度与 DSpark

**[推理调度](topics.md#scheduling)**　[异步调度](topics.md#async) · [推测解码](topics.md#spec) · [草稿接受率](topics.md#accept)

**先想**　主机（CPU）负责选请求和处理结果，设备（这里以 GPU 为例）负责计算。主机提交一轮工作后，结果要到什么时候才能交回来？

<a name="watch3291"></a>

- [54:51–1:05:00 · GPU 在等哪段 CPU 工作](https://www.bilibili.com/video/BV1214q6nE1m/?t=3291)　[暂停 1:01:54](https://www.bilibili.com/video/BV1214q6nE1m/?t=3714)　在串行时间线上圈出后处理和下一轮调度。对照[修订后的异步顺序](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L326-L336)，把上一轮后处理移到本轮前向计算下方。<br>[异步调度](topics.md#async)

沿着 worker 依次找[发起前向、处理上一轮、发起采样](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L122-L157)，再看[保存本轮状态](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L188-L197)。开启异步调度（ZOS）时，CPU 发出调用和设备完成计算可能相隔一段时间。视频发布后官方[修订过顺序说明](https://github.com/deepseek-ai/DeepInfer/commit/fb8c0ad63f1abbe96f2a1da5a09170839694d119)，本题沿用修订版。

**预测**　从空状态连续提交两轮有效工作。第 2 轮在 worker 里处理哪一轮的结果？

**动手**　逐行读 [pipeline](labs/deepinfer_lab.py)。`collect` 是本次回收的轮号，`in_flight` 是留待回收的轮号，`null` 表示没有。先遮住最后一行，猜哪份结果还没拿到。每轮只记一次状态，不模拟设备耗时或返回 token 数。

```bash
python3 labs/deepinfer_lab.py 11 --rounds 2
```

<details>
<summary>推演两轮，再排空</summary>

第 1 轮没有旧结果，留下 1。第 2 轮回收 1，留下 2。调度队列空了，调用方仍要[发起排空](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/entrypoints/llm.py#L176-L188)。`flush_inflight_reqs` 回收 2 后[把状态清空](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L295-L304)。关闭异步时，worker 会在本轮处理本轮结果。

</details>

<a name="watch5744"></a>

- [1:35:44–1:43:44 · 草稿怎样算被接受](https://www.bilibili.com/video/BV1214q6nE1m/?t=5744)　[暂停 1:40:35](https://www.bilibili.com/video/BV1214q6nE1m/?t=6035)　画面里的 α 略小于 1。找到[旧版的修正项](https://github.com/deepseek-ai/DeepInfer/blob/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9/deepinfer/model_executor/layers/tilelang_ops/cuda/fused_sample.py#L438-L443)，再看[课程版在哪里传入两组概率](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/tilelang_ops/cuda/fused_sample.py#L465-L474)。先分清采样规则和事后统计。<br>[推测解码](topics.md#spec) · [草稿接受率](topics.md#accept)

DSpark 先提议草稿，再由主模型验证。变长验证会根据置信度分配工作，CPU 先定总预算，设备再决定各请求的长度。[置信度与调度](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L299-L324)

现在只算最终接受了多少。每对计数是 `draft_tok:accept_tok`。把[计数构造](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/csrc/engine/outputs.hpp#L209-L219)、[写回位置](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/csrc/engine/outputs.hpp#L287-L294)和[离线打印公式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L79-L83)并排看。每个非空对两边都含一枚主模型 token。`0:0` 跳过。

**预测**　给定 `6:4,0:0,6:3`，只计算草稿的接受率，分子和分母各是多少？

**动手**　先跑 [acceptance](labs/deepinfer_lab.py) 的默认例子，再把最后一个 3 改成 5。检查 `drafted` 有没有变化。最后试一次没有任何草稿的情况。

```bash
python3 labs/deepinfer_lab.py 11
python3 labs/deepinfer_lab.py 11 --counts 6:4,0:0,6:5
python3 labs/deepinfer_lab.py 11 --counts 1:1,0:0
```

<details>
<summary>核对接受率，找不到视频里的常量怎么办</summary>

[默认输出](examples/deepinfer/w11.json)是 `(4 + 3 − 2) / (6 + 6 − 2) = 5/10`。第二组是 7/10。第三组没有草稿，`accept_rate` 为 `null`，分母为 0，不能记为 0%。

[旧版 DRAFT_PROB_PENALTY](https://github.com/deepseek-ai/DeepInfer/blob/9bd9cf243fc53ef9afbf8f04d391d989117d6ab9/deepinfer/model_executor/layers/tilelang_ops/common.py#L49-L53)出现在拒绝采样计算里，不能拿来当实测接受率。课程版从 [rejection_accumulate](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/tilelang_ops/cuda/random_sampling.py#L331-L354)看定点权重，再从 [rejection_select](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/layers/tilelang_ops/cuda/random_sampling.py#L494-L516)看如何选择 token，无需搜索旧常量。

</details>

**闭卷**　画出两轮提交和最后一次排空。用一句话说明回收轮数为什么不能直接充当草稿接受率的分母。[回到第 11 周](weeks/11.md)


<a name="12"></a>

## W12 · 三份记录能回答什么

**[部署与服务](topics.md#serving)**　[吞吐量](topics.md#throughput) · [TTFT](topics.md#ttft) · [P95](topics.md#p95)

**先想**　一个用户觉得第一个字出来得慢。应该去看正确率、每秒生成多少 token，还是这次请求的时间记录？这节课要为每个问题找到合适的证据。

<a name="watch7207"></a>

- [2:00:07–2:09:45 · 线上服务如何安排预填充](https://www.bilibili.com/video/BV1214q6nE1m/?t=7207)　[暂停 2:05:27](https://www.bilibili.com/video/BV1214q6nE1m/?t=7527)　找到每步时间预算。对照[线上负载均衡说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L133-L143)的 `cost(q, c)`，圈出本次要处理的长度 q 和已经算好的前缀长度 c。<br>[Prefill](topics.md#prefill) · [请求排队](topics.md#queue)

沿用第 9 周的提示。已有前缀 c = 28,672，这一步能否一次算完余下 4,096 枚？还要知道剩余时间预算和代价模型。换到公开[离线压测的 decode 窗口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L407-L419)，它测的是稳定解码阶段的步速。打开[两行教学 JSONL](examples/deepinfer/teaching.jsonl)，每一行是一组虚构数据。先找 `decode_avg_sps`（步/秒），再找每个数据并行进程的请求数 `decode_num_requests`。

**预测**　只看第一行。每秒 20 步，每步一枚主模型 token 和 5 枚草稿，固定验证且假设草稿接受率为 40%。每个用户每秒约收到几枚 token？

**动手**　沿着[官方绘图公式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/sweep/plot_pareto.py#L58-L68)读 [decode_report](labs/deepinfer_lab.py)。每步按 `1 + 5 × 0.4` 估算，乘步速得到每用户速度，再乘请求数、除以 CP 得到每卡吞吐。先改第一行的接受率，再恢复 40% 对比两行。若 `mtp_varlen` 为真，验证长度会变化，不能再乘同一个固定因子。

```bash
python3 labs/deepinfer_lab.py 12 --jsonl examples/deepinfer/teaching.jsonl --row 1 --acceptance 0.4
python3 labs/deepinfer_lab.py 12 --jsonl examples/deepinfer/teaching.jsonl --row 1 --acceptance 0.6
python3 labs/deepinfer_lab.py 12 --jsonl examples/deepinfer/teaching.jsonl --row 2 --acceptance 0.4
```

<details>
<summary>核对两条曲线的单位，选跑官方画图脚本</summary>

第一行每秒 20 步。接受率取 40% 时，`estimated_tps_per_user` 是 60，`estimated_tps_per_device` 是 240。只把假设改成 60%，两项变成 80 和 320。`full_tps_per_device` 两次都是 `20 × 8 × 6 ÷ 2 = 480`，这是按全部草稿都接受计算的。[不传接受率的默认输出](examples/deepinfer/w12.json)

恢复 40% 后，第二行是 `15 × 3 = 45` token/s/用户和 `45 × 16 ÷ 2 = 360` token/s/卡。一项下降，一项上升。两行的请求数和步速都变了，无法单靠这两行证明因果。`matches_report` 核对的是满接受口径。[字段来源](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L533-L571) · [变长开关](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L155-L171)

已准备上游源码并安装 Matplotlib 时，可在学习包根目录选跑。只读取教学数据，横轴是每用户速度，纵轴是每卡吞吐。

```bash
python3 -c "from pathlib import Path; Path('results').mkdir(exist_ok=True)"
python3 upstream/DeepInfer/examples/sweep/plot_pareto.py --mode decode --result_jsonl examples/deepinfer/teaching.jsonl --draft_acceptance 0.4 --out results/deepinfer-teaching.png
```

</details>

<a name="watch7785"></a>

- [2:09:45–2:16:52 · 正确率评测和性能压测](https://www.bilibili.com/video/BV1214q6nE1m/?t=7785)　[暂停 2:13:16](https://www.bilibili.com/video/BV1214q6nE1m/?t=7996)　在 AIME 那行找到 30 和 32，对照 [Pass@1 的统计方式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/eval/README.md?plain=1#L10-L17)。两数相乘得到什么单位？<br>[模型评测](topics.md#eval) · [吞吐量](topics.md#throughput)

**预测**　要判断慢请求的首字时间（TTFT）里，排队占了多少，应该补哪份记录？

**动手**　借用[第 12 周逐请求 CSV](examples/w12/w12-cached-raw.csv)。固定第 1 轮、输入长度 64、并发 4。用 [summarize](solutions/w12/diagnose.py) 按首字时间从小到大排，取第 95 百分位（p95）那一行，找同一行的 `queue_ms` 和 `ttft_ms`。这是本地小模型的测量练习，不能据此评估 DeepInfer 的线上延迟。

```bash
python3 solutions/w12/diagnose.py --run 1 --length 64 --concurrency 4
```

<details>
<summary>核对样本数、吞吐和等待时间</summary>

30 道题各生成 32 次，一共 960 份回答，用来统计正确率。离线 JSONL 给出解码步速。要看首字时间，才需要逐请求记录。64 条按首字时间升序排列，取 `ceil(0.95 × 64) = 61`，对应请求 31。排队约 4.407 ms，首字约 5.717 ms，排队占该请求首字时间的约 77%。[服务端 handler](labs/service.py)记录等待，[客户端 request](labs/service.py)从发出请求前计时到首枚 token。

若改按 `queue_ms` 排序，同组第 61 条是请求 51。两个指标各自的第 95 百分位可能来自不同请求，不能直接相减当成某条请求的计算耗时。[回到逐请求实验](weeks/12.md#C)

</details>

**闭卷**　分别为正确率、每卡吞吐和 p95 首字时间选一份记录。哪组数据每卡吞吐更高却让每个用户收到后续 token 的速度更慢？[回到第 12 周](weeks/12.md)


<a name="hardware"></a>

## 有合适设备再跑完整引擎

**[部署与服务](topics.md#serving)**　[模型部署](topics.md#deploy) · [吞吐量](topics.md#throughput)

**先看环境。** 这个版本列出的设备是 NVIDIA SM100 或搭配 aarch64 主机的昇腾 950。构建要求 Linux、Python 3.12、GCC 13 或更高，按设备使用 CUDA 13.2 及以上或 CANN 9.3。普通 Mac、本地 CPU 和其他型号的卡都不在这份官方支持清单中。[环境与硬件](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L33-L85)

<details>
<summary>真机分支 · 单卡检查元数据，八卡跑离线样例与压测</summary>

以下使用 NVIDIA 环境。检查元数据需 1 张可见的 SM100。后面的离线和压测示例假设有 8 张可见的 SM100，显存容量满足所选模型和批次。先在官方仓库根目录另建干净的 Python 3.12 环境，用官方构建脚本安装依赖并编译。构建会联网拉取依赖和子模块。若使用昇腾，请按[昇腾说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/README.md?plain=1#L57-L63)切换工具链、可见设备和环境变量。[构建脚本](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/build.sh) · [子模块](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/scripts/build_vendor.sh#L24-L35)

```bash
cd upstream/DeepInfer
python3.12 -m venv .venv
source .venv/bin/activate
export DEEPINFER_ACCELERATOR=nvidia
./build.sh
```

**有一张受支持的 GPU，尚无权重**　编译完成后，可以在官方仓库根目录只做[第 9 周](#watch6224)的下一步。下列命令对比 mask 和 compact 两种模式的元数据。检查[最后的等价性结论](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/yoco/yoco_equiv.py#L447-L455)后即可停下。完整模型的输出仍需另测。[官方 L1 说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/yoco/README.md?plain=1#L5-L18)

```bash
python examples/yoco/yoco_equiv.py mask-compact --keep-tokens 140 --window 128
```

**八卡样例先确认权重位置。** 默认模型为 `deepseek-ai/DeepSeek-V4.1-Flash-1017`。以下命令要求先把 `DEEPINFER_MODEL_DIR` 设置为本地已准备的可信模型目录。找不到目录时不要继续，官方示例可能转去下载权重。保持上一个终端和目录。[路径解析](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/_config.py#L56-L65) · [示例参数](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/README.md?plain=1#L3-L19)

```bash
export WORLD_SIZE=1 RANK=0
export CUDA_VISIBLE_DEVICES=0,1,2,3,4,5,6,7
export DEEPINFER_USE_NEXTN_DECODE=5 DEEPINFER_ENABLE_MTP_VARLEN=0
test -n "$DEEPINFER_MODEL_DIR" && test -f "$DEEPINFER_MODEL_DIR/config.json" &&
python examples/offline_inference.py --ep 8 --cp 1
```

记录 `output_tokens`、`accept_rate`、`decode_ppl`。需要检查结构化输出时另加 `--check_structured_output`。这里的 `WORLD_SIZE=1` 是示例启动器看到的节点数，第 8 周脚本内的 `world_size` 是 DP × CP，含义不同。[设备分配](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L71-L80)

**再测固定长度。** 保持同一份权重和并行度。下面把两个请求数的结果分别写入新目录，显式设置固定验证长度，避免继承其他实验的环境。官方压测脚本会追加 JSONL，重复实验要区分行号和参数。[测量窗口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/README.md?plain=1#L69-L99)

```bash
export PROFILE=0 DEEPINFER_USE_NEXTN_DECODE=5 DEEPINFER_ENABLE_MTP_VARLEN=0
if test -n "$DEEPINFER_MODEL_DIR" && test -f "$DEEPINFER_MODEL_DIR/config.json" && run_dir=$(mktemp -d); then
  echo "$run_dir"
  for n in 8 16; do
    python examples/benchmark.py --ep 8 --cp 1 --decode_num_requests "$n" --result_jsonl "$run_dir/n$n.jsonl" || break
    python ../../labs/deepinfer_lab.py 12 --jsonl "$run_dir/n$n.jsonl"
  done
fi
```

核对输出 `matches_report`，解释两组的每卡吞吐与步速。要评估真实接受率，需要同一分布和解码设置的独立记录。单纯换一个固定百分比只能做敏感性分析。若测动态验证，请用新的结果文件并删除 `--acceptance`。本学习包没有在这些设备上实测上述构建和推理。

</details>

<a name="finish"></a>

## 专题验收

**[部署与服务](topics.md#serving)**　[推理引擎](topics.md#engine) · [吞吐量](topics.md#throughput) · [请求排队](topics.md#queue)

用三道题检查能否独立读代码、复算指标并说明结论的适用范围。第 12 周最后 5 分钟先写要点，完整推导可放进结业报告。

1. **画图**　合上资料，从入口画到排空。标出一次 CPU 与设备重叠，再用两种颜色的箭头表示专家权重迁移和 token 分发。[重看并行](#08) · [重看调度](#11)
2. **算数**　解释同一模型为什么可能出现 144 个推理槽、140 个末尾查询和 68 字节的索引向量。分别说出改变哪个输入才会让数字变动。[重看窗口](#09) · [重看格式](#10)
3. **判断部署边界**　用[教学表](examples/deepinfer/teaching.jsonl)第 2 行假设接受率为 60%，写出两项速度和单位。若改成变长验证，哪里要停下来？列出还缺哪些数据才能讨论 p95 首字时间。[重看压测](#12) · [附到结业报告](review.md#report)

<details>
<summary>验收参考 · 怎样说清限制</summary>

请求进队后调度器选批次，worker 发起本轮前向时可处理上轮输出，结束仍须排空。专家调整位置搬权重，分发搬 token 数据。固定版开启草稿时，推理环用 128 + 3 × 5 + 1，模型最大宽度变化会影响它。140 是显式传入 `--yoco_clip` 且省略数值时的选项，可手动指定其他合法长度。128 维索引向量占 64 + 4 = 68 B，维度改变时两项都变。

固定验证下第 2 行每用户约 `15 × (1 + 5 × 0.6) = 60` token/s，每卡约 `60 × 16 ÷ 2 = 480` token/s。变长时停止固定倍率换算。还需要同一负载下逐请求的发出、排队和首 token 到达记录。线上另有缓存服务、阶段拆分和 DP 副本均衡。[计量方法](#12) · [范围说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L38-L44)

</details>

[回第 8 周](weeks/08.md) · [复习调度](weeks/11.md) · [回到服务实验](weeks/12.md) · [视频课表](videos.md)

本专题由 AI 辅助整理。按发布者章节检查了九段的时间范围，每段抽查了标出的暂停画面，未逐秒听完整场讲解。原视频归创作者所有，官方代码以链接指向固定版本。五节练习使用本学习包的教学实现，示例数字不能当作 DeepSeek 的设备性能。
