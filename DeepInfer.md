# DeepInfer 源码实验室

[课程总览](README.md) · [DeepSeek 官方仓库](https://github.com/deepseek-ai/DeepInfer) · [部署问答](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md)

从一条请求出发，读懂 DeepSeek 的离线推理引擎。最后要能回答两个问题。请求在哪里被排进批次？报表上的吞吐量和用户实际收到的 token 有什么关系？

**怎么安排**　直接学可按 [并行](#08) → [缓存](#09) → [精度](#10) → [调度](#11) → [压测](#12) 走五节课。跟原计划学时，每周用第 8 小时完成一节。如果只有 6–7 小时，用 C 课原有的 15 分钟源码阅读时段，看周计划标出的片段并回答问题，深入实验留到有空时做。两种安排都不增加核心课次。

**每节 60 分钟**　视频与回放 25 分钟、对照源码 15 分钟、动手 15 分钟、闭卷 5 分钟。每节先预测，最后再展开核对。视频短于 25 分钟时，用剩余时间画图。九段选读合计 1 小时 25 分 09 秒。

**资料版本**　主视频是[逐梦苍穹AI 的中文走读](https://www.bilibili.com/video/BV1214q6nE1m/)，页面标注含 AI 生成内容，对照旧提交 `9bd9cf2`。另有 [vLLM 社区专题](https://www.bilibili.com/video/BV1cgHP6BEp1/)可替换回放。视频只作导览，以下文件和行号按 [DeepSeek 官方提交 cdd32f0](https://github.com/deepseek-ai/DeepInfer/commit/cdd32f0ce5827ccdb817745d961d27c5353ec61e) 核对。播放器没有跳转时，按标注的原片时间手动定位。请在结束点自行暂停。

<a name="start"></a>

## 从这里开始

**先做一个能在本机验证的预测。** 8 张设备跑注意力，若每 2 张分担一个上下文，能分成几组？在学习包根目录执行。只用 Python 标准库，无需安装 DeepInfer。

```bash
python3 labs/deepinfer_lab.py 08 --ep 8 --cp 2
```

若输出中的 `dp` 为 4、`world_size` 为 8，你已经核对了离线示例的一条配置规则。五项教学实验只做参数检查和算术复算，不运行大模型，也不会下载权重。可以直接查看[练习源码](labs/deepinfer_lab.py)和[第一份示例输出](examples/deepinfer/w08.json)。

**划清发布范围。** 公开实现提供 DeepSeek-V4.1-Flash 的离线推理路径。引擎能管理运行时缓存，但生产部署所需的完整缓存服务、视觉编码与预填充及解码的独立部署、DP 副本间负载均衡仍需补齐。先区分“仓库里可以读到的代码”和“部署问答描述的系统”。[发布范围](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L1-L44) · [线上架构](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L23-L54)

<details id="deepinfer-source" class="di-setup">
<summary>准备官方源码 · 已有源码可跳过克隆</summary>

本机若已有 `upstream/DeepInfer`，直接运行下方的源码定位脚本。新克隆的学习包不携带上游仓库。首次取源码时，在学习包根目录运行下面两行，把它放进已忽略的独立目录。只读源码无需拉取内核子模块。

```bash
git clone --no-checkout https://github.com/deepseek-ai/DeepInfer.git upstream/DeepInfer
git -C upstream/DeepInfer checkout --detach cdd32f0ce5827ccdb817745d961d27c5353ec61e
```

本地交互版的“源码打开方式”默认选 GitHub。若已检出固定版本并安装了 VS Code 或 Cursor，可切到对应编辑器打开官方文件。检查调用点时不导入上游包。源文件放在其他位置，可以给脚本传 `--repo` 和实际目录。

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

先猜每一步把什么交给下一步，再打开链接。下面是代码阅读顺序，执行时多个步骤会重叠。用[本地定位脚本](labs/deepinfer_trace.py)或[12 个调用点](examples/deepinfer/trace.json)核对。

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

<a name="08"></a>

## W08 · 从离线入口到专家并行

- [43:23–54:51 · 请求经过哪些组件](https://www.bilibili.com/video/BV1214q6nE1m/?t=2603)
- [1:13:46–1:26:30 · 并行与专家负载](https://www.bilibili.com/video/BV1214q6nE1m/?t=4426)

**先想**　同样 8 张设备，怎样把注意力的上下文并行度从 1 改到 2？专家并行度会自动加倍吗？

**对照源码**　EP 是专家并行，CP 是上下文并行，DP 是数据并行。读[离线入口](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L8-L27)，先算默认 DP，再检查 `DP × CP` 能否被 EP 整除。比较 [benchmark 入口的额外约束](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L71-L80)。设备组有重叠，直接把三个数字相乘会重复计数。

**动手**　固定 EP，比较两次的 `dp` 与 `world_size`。再试 `--cp 3`，解释为什么检查不通过。

```bash
python3 labs/deepinfer_lab.py 08
python3 labs/deepinfer_lab.py 08 --ep 8 --cp 2
```

**闭卷**　用一张图解释四个双卡 CP 组和一个八卡 EP 组如何复用同一批设备。专家负载偏斜时，EPLB 在重新安排什么？

<details>
<summary>核对并行组与真实部署的差别</summary>

DP 从 8 变成 4，设备总数仍为 8，EP 保持 8。CP 取 3 时，按入口默认规则得到 DP=2，总数为 6，无法容纳完整的 8 路 EP 组。这只是入口算式。部署问答在该版本中描述了不使用 CP 的生产设置，不能把教学配置当作线上拓扑。EPLB 根据历史负载安排逻辑专家的物理副本，和跨 DP 副本分流请求是两个问题。[专家放置策略](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/model_executor/eplb/policy.py#L55-L96) · [部署拓扑](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L43-L54) · [负载均衡](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L121-L143)

</details>

[本地 topology](labs/deepinfer_lab.py) · [核对输出](examples/deepinfer/w08.json) · [回到第 8 周](weeks/08.md)

<a name="09"></a>

## W09 · 哪部分 KV 可以复用

- [1:05:00–1:13:46 · 显存与缓存](https://www.bilibili.com/video/BV1214q6nE1m/?t=3900)
- [1:43:44–1:51:47 · 长上下文与有限回放](https://www.bilibili.com/video/BV1214q6nE1m/?t=6224)

**先想**　一个 32,768 token 的提示，只有末尾 4,096 枚需要重新计算。已缓存部分有多少？它和一次 prefill 能放多少 token 是同一个数吗？

**对照源码**　先找 [cached_tokens 和 CP 对齐](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L82-L103)。再看 [SWA 状态尺寸](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L90-L112)，区分推理窗口、回退余量和 YoCo 额外保留的部分。滑动窗口注意力简称 SWA。

**动手**　固定总长度，让未缓存后缀翻倍。可另试 `--cp 2 --batch 31` 来核对对齐单位。

```bash
python3 labs/deepinfer_lab.py 09
python3 labs/deepinfer_lab.py 09 --uncached 8192
```

**闭卷**　画出单个请求的缓存前缀与待算后缀，再解释为什么只用平均命中率还估不出 TTFT。

<details>
<summary>核对长度、对齐与存储层次</summary>

已缓存长度从 28,672 减到 24,576。CP=2 时批预算按 4 对齐，31 向下取成 28。该数表示对齐后的批预算。线上前缀查找、传输、排队和剩余计算都会影响首字时间。生产说明把分页 block KV 与 SWA 状态分开管理，不能用第 9 周小模型的每 token 字节数套算整套系统。[存储分层](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L163-L180) · [命中与重算](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L233-L245)

</details>

[本地 prefill](labs/deepinfer_lab.py) · [核对输出](examples/deepinfer/w09.json) · [回到第 9 周](weeks/09.md)

<a name="10"></a>

## W10 · FP4 存储里还有哪些字节

- [1:26:30–1:35:44 · 算子与低精度](https://www.bilibili.com/video/BV1214q6nE1m/?t=5190)

**先想**　128 个 4 位数只用 64 字节。为什么 indexer 的一条 128 维缓存向量还要多占 4 字节？

**对照源码**　看 [索引缓存计量](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L75-L82) 和 [V4.1 的缓存布局](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L146-L157)。分别标出码值和缩放因子。再对照 [Main KV、Indexer KV 和路由专家权重的格式](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L267-L275)。

**动手**　把教学输入的索引向量长度翻倍，另外两种布局保持不变。回放时找出讲解中权重和缓存各自的量化对象。

```bash
python3 labs/deepinfer_lab.py 10
python3 labs/deepinfer_lab.py 10 --index-dim 256
```

**闭卷**　把索引向量的字节数写成“码值 + 缩放因子”。还缺哪些信息才能估出一条请求的总缓存？

<details>
<summary>核对三种布局</summary>

索引向量每 32 个值带一个 1 B 缩放因子，128 维为 64 + 4 = 68 B，256 维为 128 + 8 = 136 B。该版本的 512 维主缓存 FP4 格式每 16 项一组，共 256 + 32 = 288 B。SWA 的 MXFP8 示例为 512 + 16 = 528 B。实际要分层统计、考虑压缩率、窗口、页和有效位置，不能把这三个数相加当作每个输入 token 的总成本。[缓存分配代码](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/cache_engine.py#L118-L165)

</details>

[本地 storage](labs/deepinfer_lab.py) · [核对输出](examples/deepinfer/w10.json) · [回到第 10 周](weeks/10.md)

<a name="11"></a>

## W11 · 异步调度与 DSpark

- [54:51–1:05:00 · 调度器如何选请求](https://www.bilibili.com/video/BV1214q6nE1m/?t=3291)
- [1:35:44–1:43:44 · 草稿、验证与采样](https://www.bilibili.com/video/BV1214q6nE1m/?t=5744)

**先想**　如果第 N 轮执行期间还没有拿到本轮采样结果，CPU 怎样准备下一轮？最后一次前向完成后能立刻退出吗？

**对照源码**　先追 [worker 第 N 轮](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/worker/worker.py#L114-L197)。再看 [调度与变长验证的衔接](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/doc/inference_deployment_qa.md?plain=1#L322-L336)。DSpark 使用置信度来安排验证工作。异步调度时 CPU 可以先定总预算，再由设备按请求细分。不要把 Python 发起调用的顺序直接当作设备完成的顺序。官方在视频发布后[修正过异步调度顺序](https://github.com/deepseek-ai/DeepInfer/commit/fb8c0ad63f1abbe96f2a1da5a09170839694d119)，此处按修订后的顺序练习。

**动手**　先看[每步计数如何构造](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/csrc/engine/outputs.hpp#L209-L219)，再对照[官方接受率计算](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/offline_inference.py#L75-L87)。每对数字表示 `draft_tok:accept_tok`，教学输入中 `0:0` 不计数。固定草稿数，只改变第二次验证接受的数量。

```bash
python3 labs/deepinfer_lab.py 11
python3 labs/deepinfer_lab.py 11 --counts 6:4,0:0,6:5
```

**闭卷**　画出 forward(N)、上轮结果回收、sample(N) 和末尾排空。再解释为什么第一组的接受率不是 7/12。

<details>
<summary>核对两个计数和最后一步</summary>

第一组为 `6:4,0:0,6:3`。两个非空计数各包含一枚主模型 token，草稿数为 12 − 2 = 10，接受数为 7 − 2 = 5，接受率 50%。第二组为 70%。没有草稿时接受率无定义。异步路径里，worker 发起本轮前向、处理上一轮、发起本轮采样，最后仍可能留着在途结果。引擎要排空后再结束。[计数写回位置](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/csrc/engine/outputs.hpp#L282-L296) · [排空调用](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/deepinfer/engine/llm_engine.py#L996-L1001)

</details>

[本地 acceptance](labs/deepinfer_lab.py) · [核对输出](examples/deepinfer/w11.json) · [回到第 11 周](weeks/11.md)

<a name="12"></a>

## W12 · 从步速复算吞吐量

- [2:00:07–2:09:45 · 开源引擎与完整服务](https://www.bilibili.com/video/BV1214q6nE1m/?t=7207)
- [2:09:45–2:16:52 · 上手与对比](https://www.bilibili.com/video/BV1214q6nE1m/?t=7785)

**先想**　压测输出 `decode_avg_sps`，单位是每秒解码步数。每步包含 5 枚草稿且只有 40% 被接受时，能直接乘 6 当作每用户输出速度吗？

**对照源码**　先看[稳态窗口与满接受口径](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L392-L419)，再看 [JSONL 的字段](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L533-L571)和[官方画图脚本](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/sweep/plot_pareto.py#L58-L68)。N 为每个 DP rank 的请求数，CP 为上下文并行度，k 为草稿长度，a 为假设的逐 token 接受率。

- 满接受的每卡吞吐为 `步速 × N × (1 + k) ÷ CP`。
- 仅对固定长度验证，估算每用户速度用 `步速 × (1 + k × a)`，每卡吞吐再乘 `N ÷ CP`。
- 若 `mtp_varlen` 开启，不再套第二条。此时验证长度是动态的，官方绘图逻辑也拒绝这种固定长度校正。[开关默认值](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/benchmark.py#L155-L171)

**动手**　以下两行读取同一份[教学 JSONL](examples/deepinfer/teaching.jsonl)。它只有两个虚构点，用来练习读报表。真实测量需用自己的输出文件替换它。

```bash
python3 labs/deepinfer_lab.py 12 --jsonl examples/deepinfer/teaching.jsonl --row 1 --acceptance 0.4
python3 labs/deepinfer_lab.py 12 --jsonl examples/deepinfer/teaching.jsonl --row 2 --acceptance 0.4
```

**闭卷**　哪一组每卡吞吐更高？哪一组每用户速度更高？若要判断排队是否拖慢首字时间，需要再采集什么？

<details>
<summary>核对结果，试跑官方画图工具</summary>

第一组步速 20、N=8、CP=2、k=5。满接受为 480 token/s/卡。按 a=0.4 估算，得到 60 token/s/用户和 240 token/s/卡。第二组步速 15、N=16，其余条件相同，得到 45 token/s/用户和 360 token/s/卡。对第二组的真实体验仍须测逐请求的排队、TTFT 和后续 token 时间。[第 12 周逐请求练习](index.html#w12-C)

已准备上游源码并安装 Matplotlib 时，可从学习包根目录运行官方绘图脚本。下面仅使用教学数据。图像保存在 `results/`，不需要 GPU。

```bash
python3 -c "from pathlib import Path; Path('results').mkdir(exist_ok=True)"
python3 upstream/DeepInfer/examples/sweep/plot_pareto.py --mode decode --result_jsonl examples/deepinfer/teaching.jsonl --draft_acceptance 0.4 --out results/deepinfer-teaching.png
```

</details>

[本地 decode_report](labs/deepinfer_lab.py) · [不传接受率的默认输出](examples/deepinfer/w12.json) · [回到第 12 周](weeks/12.md)

<a name="hardware"></a>

## 有合适设备再跑完整引擎

**先看环境。** 这个版本列出的设备是 NVIDIA SM100 或搭配 aarch64 主机的昇腾 950。构建要求 Linux、Python 3.12、GCC 13 或更高，按设备使用 CUDA 13.2 及以上或 CANN 9.3。普通 Mac、本地 CPU 和其他型号的卡都不在这份官方支持清单中。[环境与硬件](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L33-L85)

<details>
<summary>真机分支 · 先跑离线样例，再做受控压测</summary>

以下示范假设单机已分配 8 张可见的 SM100，显存容量满足所选模型和批次。先在官方仓库根目录另建干净的 Python 3.12 环境，用官方构建脚本安装依赖并编译。构建会联网拉取依赖和子模块。若使用昇腾，请按[昇腾说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/README.md?plain=1#L57-L63)切换工具链、可见设备和环境变量。[构建脚本](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/build.sh) · [子模块](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/scripts/build_vendor.sh#L24-L35)

```bash
cd upstream/DeepInfer
python3.12 -m venv .venv
source .venv/bin/activate
export DEEPINFER_ACCELERATOR=nvidia
./build.sh
```

**先确认权重位置。** 默认模型为 `deepseek-ai/DeepSeek-V4.1-Flash-1017`。以下命令要求先把 `DEEPINFER_MODEL_DIR` 设置为本地已准备的可信模型目录。找不到目录时不要继续，官方示例可能转去下载权重。保持上一个终端和目录。[路径解析](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/_config.py#L56-L65) · [示例参数](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/examples/README.md?plain=1#L3-L19)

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

1. **画图**　合上资料，画出请求入队、调度、前向、采样和最后在途输出的回收。标出至少一次 CPU 与设备重叠。
2. **算数**　从一条记录给出步速、每 rank 请求数、CP、草稿长度和是否变长。先判断能否使用固定长度公式，再展示计算。说明为什么从这些量不能推出端到端 TTFT。
3. **判断部署边界**　列出从离线示例走到线上服务仍要补的三件事。给两项观测指标各配一个能改变它的单变量实验。把答案附在[第 12 周结业报告](index.html#review-report)后。

<details>
<summary>验收参考 · 怎样说清限制</summary>

例：请求进入 LLM 后拆分、入队。调度器决定这一轮的批次。worker 发起本轮前向，可以在设备计算时处理上一轮。采样结果可能延后一轮返回，退出前要排空。假设固定验证，第一份教学输入每用户估算 60 token/s、每卡估算 240 token/s。这里没有客户端时钟、网络或排队记录。生产系统还需要缓存服务、阶段拆分和 DP 副本均衡。固定并发只改未命中后缀长度，观察首字时间。固定长度只改请求数，观察每卡吞吐与用户速度。[请求路径](#trace) · [计量方法](#12) · [范围说明](https://github.com/deepseek-ai/DeepInfer/blob/cdd32f0ce5827ccdb817745d961d27c5353ec61e/README.md?plain=1#L38-L44)

</details>

[回第 8 周](weeks/08.md) · [复习调度](weeks/11.md) · [回到服务实验](weeks/12.md) · [视频课表](videos.md)

本专题由 AI 辅助整理。原视频归创作者所有，官方代码以链接指向固定版本。五个实验是本学习包的独立教学实现，示例数字不能当作 DeepSeek 的设备性能。
