# 本地实验手册

[总指南](../README.md) · [第 1 周](../weeks/01.md) · [样例结果](../examples/README.md) · [验收表](../review.md)

**从小处开始。** 核心代码使用 Python 和 PyTorch。新环境的依赖清单也装入 NumPy，以便 PyTorch 初始化。程序在 CPU 上运行，不下载数据、不开云资源。第 7 周会启动两个本机进程，第 12 周短暂监听本机回环地址，完成压测后关闭。选修实验单独列在后面。[运行入口](run.py) · [通信代码](systems.py) · [本地服务](service.py)

**[昇腾训推实战](../Ascend.md)**　只用标准库可运行 `python3 labs/ascend.py all`。想看服务达标率，运行 `python3 labs/ascend.py measure --ttft 5`。想做真实模型实验，从[共享前缀](../Ascend.md#reuse)和[本机压测](../Ascend.md#measure)开始。已有设备环境再看[检查步骤](../Ascend.md#hardware)。

**[前沿系统精读](../Frontier.md)**　例如 `python3 labs/frontier.py moe --case 3` 只跑第 3 讲的第三组，核对 `idle_ms` 和 `serial_ms`。去掉 `--case 3` 运行本讲三组。`python3 labs/frontier.py all` 用标准库运行全部六讲。[六个函数](frontier.py) · [18 组输出](../examples/frontier/cases.json)

**[Qwen 小模型实战](../Qwen.md)**　第一条命令是 `python3 labs/qwen_lab.py check`。从[环境准备](../Qwen.md#start)开始。先看[工单与奖励](qwen_practice/task.py)，接着读[推理与采样](qwen_practice/engine.py)、[训练循环](qwen_practice/train.py)和[本机服务](qwen_practice/service.py)。使用[独立依赖](qwen-requirements.txt)，结果保存在 `results/qwen/`。

**[DeepInfer 实验](../DeepInfer.md)**　只用标准库。在根目录运行 `python3 labs/deepinfer_lab.py 08 --placement 5,1,4`，核对[专家搬运 placement](deepinfer_lab.py)。在[20 条核心命令与输出](../examples/deepinfer/walkthrough.json)中按完整命令查找。准备好[上游源码](../DeepInfer.md#start)后，还能用[静态定位脚本](deepinfer_trace.py)追踪请求，或核对[八格练习 visibility](deepinfer_yoco.py)与[官方参考函数](../DeepInfer.md#watch6224)的结果。运行完整引擎前先检查[环境与设备](../DeepInfer.md#hardware)。

## 开始运行

还没装好 PyTorch 时，可先用[随堂图解与代码](../notebooks/README.md)手算。每周一题，网页可直接换条件，Python 例子只用标准库。核心实验仍按下面的步骤运行。

在解压或克隆后的文件夹里打开终端。看到 `index.html` 和 `labs/` 就到了学习包根目录，文件夹叫什么都可以。本地双击 [index.html](../index.html) 后可用“复制含路径命令”，自动切到实际目录。通过浏览器访问托管的网页时，请先在终端进入自己的克隆目录。

```bash
python3 -c "import torch; print(torch.__version__, torch.distributed.is_gloo_available())"
python3 labs/run.py 01
```

本机测试环境是 Python 3.12.0、PyTorch 2.11.0、macOS arm64，Gloo 可用。[默认运行记录](../examples/w01/w01-base.json) 里的 `env` 可作对照。若能看到形状和配对结果，直接回到周指南。**已有可用环境就跳过安装。**

如果缺少 PyTorch，可用 Python 3.12 建立独立环境。安装时需要网络和磁盘空间。[PyTorch 官方安装说明](https://pytorch.org/get-started/locally/)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r labs/requirements.txt
python3 labs/run.py 01
```

终端命令按 macOS 和 Linux 编写。Windows 本地打开交互指南时，核心 Python 命令会切换为 PowerShell 写法。直接读 Markdown 时，可用 `py -3.12 -m venv .venv` 建立环境，运行 `.\.venv\Scripts\Activate.ps1` 激活后用 `python` 代替 `python3`。如果不能激活，直接用 `.\.venv\Scripts\python.exe` 安装依赖并运行脚本。每次新开终端，请确认在使用装过依赖的 Python 环境。

## 基准、改变量、独立测试

| 目的 | 命令或文件 |
|---|---|
| 跑默认值 | `python3 labs/run.py 02` 写入 `results/w02-base.json`。重复同名命令会更新同名报告。 |
| 只改一个变量 | `python3 labs/run.py 02 --lr 0 --tag freeze` 写另一份报告。`--tag` 只影响结果文件名。 |
| 看所有参数 | `python3 labs/run.py --help`，每个选项前有适用周数。 |
| 做独立题 | 编辑 [my_lab.py](my_lab.py) 里当周的函数，删掉它的 `raise NotImplementedError`，换成自己的实现。不要改其他函数。 |
| 自测 | `python3 labs/check.py 02`。未写时显示题意和提示，退出码为 1。通过会显示 1/1。结业再用 `python3 labs/check.py all`。验收走公开样例，还要自己构造边界条件。 |
| 复核参考实现 | `python3 labs/check.py 02 --reference`。对所有周用 `python3 labs/check.py all --reference`。不导入和覆盖你的作业。 |
| 看一个小例子 | `python3 solutions/w02/solution.py`。详细推导看[全部题解](../solutions/README.md)，数值证据看[测量记录](../examples/README.md)。 |

默认 W03 会写入 `results/w03-mid.pt` 与 `results/w03-base.pt`，再次运行会更新它们。W04、09、10、12 复用默认基座，缺失时自动训练一次。W04 只在内存里加载低秩适配器，推理和结业压测仍用复制任务的基座。[训练实现](training.py)

**换种子时保留基座。** 单独指定 `--tag` 只改变报告名。第 3 周可同时加 `--isolated` 和非默认标签，例如 `python3 labs/run.py 03 --seed 73 --isolated --tag gate`。该轮权重写到 `results/runs/w03-gate/`，报告写到 `results/w03-gate.json`。要保留多次测量，请换标签。两组验收命令见[第 1 关](../index.html#review-gate1)。

### 把一周浓缩成一次可复现的实验

| 周 | 查看函数 | 唯一优先观察量 | 再改一个条件 |
|---|---|---|---|
| [01](../weeks/01.md) | [targets 和 Block.forward](tiny.py) | 修改未来输入后，前缀 logits 有无变化 | `--number 17` |
| [02](../weeks/02.md) | [train_step](training.py) | 训练与留出整串正确率之差 | `--lr 0` |
| [03](../weeks/03.md) | [save、restored](training.py) | 恢复分支与连续分支的最大参数差 | `--reset-opt` |
| [04](../weeks/04.md) | [LowRank](training.py) | 两个任务各自的整串正确率 | `--rank 2` |
| [05](../weeks/05.md) | [w05](systems.py) | 不足一块的位置数 | `--tile 64` |
| [06](../weeks/06.md) | [tiled_attention](systems.py) | 各块与全量基准的最大绝对误差 | 两组都加 `--profile`，只改变 `--tile` |
| [07](../weeks/07.md) | [_ddp_worker](systems.py) | 与全局梯度的误差 | `--uneven` 对应 2 + 6，另可用 `--rank0 1` 指定 1 + 7 |
| [08](../weeks/08.md) | [w08](systems.py) | 局部结果相加的重建误差 | `--parts 4` |
| [09](../weeks/09.md) | [stream](tiny.py) | 每次前向的输入长度和 KV 占用 | `--prompt 64`，两组都生成 5 枚 |
| [10](../weeks/10.md) | [fake_quant](inference.py) | 反量化后 logits 均方根误差 | `--bits 4` |
| [11](../weeks/11.md) | [schedule](inference.py) | 占满槽位的时间和首轮号 | `--slots 3` 或 `--block 8` 分开改 |
| [12](../weeks/12.md) | [handler、request、w12](service.py) | 配对请求的 TTFT、TPOT 和服务端排队 | `--no-cache` |

## 每周例子以外的几次加练

| 周 | 单独运行 | 先预测，再查结果 |
|---|---|---|
| 03 | `python3 labs/budget.py` | 训练 token 一样，更新步数相同吗？[原始曲线](../examples/w03/budget.json) |
| 05 | `python3 labs/device_add.py --device cpu` | 同一组输入先核对误差。已有真机可换 `cuda` 或 `npu`，需安装相配套的后端。[计时口径](../solutions/w05/README.md) |
| 06 | `python3 labs/compile_demo.py --backend eager` | 先看图捕获，再切换到 `--backend inductor` 观察编译路径。Inductor 需要本机 C++ 工具链，首次调用可能较久。[计时记录](../solutions/w06/README.md) |
| 11 | `python3 labs/run.py 11 --lengths 1,1,2,2,6,8 --tag sorted` | 改入队顺序，比较总轮数和第一枚到达轮次。[记录](../examples/w11/w11-sorted.json) |
| 12 | `python3 solutions/w12/diagnose.py` | 默认读取仓库样例。复核自己的数据加 `--folder results`，还可以改变 `--run`、`--length`、`--concurrency`、`--ttft` 与 `--tpot`。[结业报告](../solutions/capstone.md) |

## 结业压测

先在已有样例上试 `python3 labs/compare.py --example`。再运行下方完整的两组对照。默认从 `results/` 读取，写入 `results/w12-report.md`。开和关的标签需分别用 `cached`、`plain`。两次实验保持模型、请求数、轮次和并发相同。[统计校验代码](compare.py)

```bash
python3 labs/run.py 12 --requests 64 --repeat 3 --tag cached
python3 labs/run.py 12 --requests 64 --repeat 3 --tag plain --no-cache
python3 labs/compare.py
```

1. 原始 CSV 每个请求一行。第 1 个助手角色事件不计作输出。有 5 枚有效 token 时，TPOT 的分母是 4。默认以最后一枚 token 到达作为生成结束，组吞吐包括客户端完成组内所有请求的墙钟时间。[SSE 代码](service.py)
2. 每轮把请求值从小到大排，第 `ceil(p × N)` 个作为分位数，序号从 1 起。例子里 64 个请求的 P95 对应第 61 个值。最终表按组取三轮各自 P95 的中位数，区别于合并 192 个值后直接取 P95。[汇总实现](compare.py)
3. 先看每组成功数和输出是否一致。程序遇到请求不完整会报错停止。每个测试用固定 5 枚输出，客户端按并发上限闭环发请求。服务端一个锁串行执行模型，每请求新建本机连接。`queue_ms` 只计锁等待。客户端和服务端共享一台机器，时间会受线程调度、系统负载、温度影响，不能直接推算真实 GPU 服务的容量。

## 加练 · 用公开模型观察训练前后变化

**适合第 3 周或第 9 周，用时约 45 分钟。** 先看 [Karpathy 讲验证损失与评测的 3:23:10–3:43:05](https://www.youtube.com/watch?v=l8pRSuU81PU&t=12190s)。先猜同一段文本在训练起点与训练后，哪一个平均交叉熵更低。第 9 周再看一次完整前向和缓存前向的误差。

脚本支持 [EleutherAI Pythia-14M](https://huggingface.co/EleutherAI/pythia-14m) 的两个公开快照 [step0](https://huggingface.co/EleutherAI/pythia-14m/tree/step0) 和 [step143000](https://huggingface.co/EleutherAI/pythia-14m/tree/step143000)，约 58 MiB，首次下载后存入学习包的 `.models/pythia-14m`。两份模型的配置和分词器相同，权重不同。选择这个小模型是因为能在同一台 CPU 上比较训练过程中的两个时间点。[项目介绍](https://github.com/EleutherAI/pythia) · [脚本与精确版本](pythia.py)

```bash
python3 labs/pythia.py
python3 labs/pythia.py --text "A small model predicts the next token."
```

仓库不附带模型权重，已有本地缓存时跳过下载。如果使用新环境，先 `python3 -m pip install -r labs/optional.txt`。首次运行缺少模型时才需要 `python3 labs/pythia.py --fetch`。脚本固定两个 revision，核验文件摘要，只接收这两份 safetensors、词表及配置。默认不联网。每次把文本和结果写到 `results/pythia.json`，重跑会覆盖，想保留自拟文本请先另存。

1. 两个检查点用同一分词器，逐 token 求平均交叉熵。首个输入没有更早的上下文，本例 48 枚 token 对应 47 项预测。读 `mean_ce_nats` 与 `perplexity`，两者关系是后者等于前者的指数。只在同一分词、同一段文本下比较。[困惑度定义](https://huggingface.co/docs/transformers/en/perplexity)
2. 取最后一个位置，一次完整处理 48 枚输入，另一次先存前 47 枚的 KV 再输入第 48 枚。比较 `cache_before`、`cache_after`、`same_top1` 及 `cache_logit_max_abs`。
3. 同一模型再用 `model.double()` 复测。看 `max_abs_by_hidden_state` 判断差异在哪个输出放大。模型张量转为双精度无法保证所有内部算子都使用双精度，框架可能在部分步骤显式转换类型。[数值精度说明](https://docs.pytorch.org/docs/2.11/notes/numerical_accuracy.html) · [GPT-NeoX 实现](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/models/gpt_neox/modeling_gpt_neox.py)

<details>
<summary>查看本次实测，先预测再展开</summary>

固定短文上，FP32 的平均交叉熵由 11.1692 降到 4.0298。训练结束时，同一输入两种算法的首选 token 一致，但 FP32 最大 logits 差约 0.00478，未通过原定逐元素容差。模型张量切换为 FP64 后，该差值约 3.38 × 10⁻¹⁴。保留相同容差。这说明此例的差异对数值精度敏感，不能仅凭文本相同就断言中间计算完全一致。一段短文也无法代表通用能力。[本地原始结果](../examples/w03/pythia.json)

</details>


## 选修一 · 真实分词器与本地自然语言模型

[Qwen 实验](qwen_probe.py) 与核心训练分开。若已有 Qwen2.5-0.5B-Instruct 的词表和配置，可直接运行前两行。普通分词不加聊天模板。缓存缺失时可用第三行按需联网获取这几份文件，不拉取模型权重。[模型卡](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) · [配置](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/config.json)

```bash
python3 labs/qwen_probe.py
python3 labs/qwen_probe.py --text "Why is LLM inference slow?"
python3 labs/qwen_probe.py --fetch-tokenizer
```

如果另建了隔离环境，选修分词用 `python3 -m pip install tokenizers==0.22.1 huggingface-hub==0.36.2`。有完整官方权重再安装 `python3 -m pip install transformers==4.57.6 safetensors==0.6.2`，执行 `python3 labs/qwen_probe.py --generate --path /你的本地模型目录`。目录要有 `model.safetensors`、配置和完整分词文件。该分支使用聊天模板、CPU FP32 和 greedy 解码，最多新增 24 个 token。比较原文与[加模板](https://huggingface.co/docs/transformers/en/chat_templating)后的 token 数。

只有分词文件时，程序不会产生自然语言回答。已用官方完整权重实测这个生成入口。要进一步训练并部署同一模型，请进入 [Qwen 实战](../Qwen.md)。

## 选修二 · 有 NVIDIA GPU 时做真机迁移

先确认是已有、可用的 Linux GPU 环境，按当前版本的 [GPU 安装页](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/)和 [Quickstart](https://docs.vllm.ai/en/stable/getting_started/quickstart/) 配置。以下示例需已有 vLLM 环境和可加载的模型，使用模型 ID 时可能下载权重。若使用云 GPU，费用按实际租用时长计算。**不影响 12 周本机验收。**

先查看 `vllm --version`、`vllm serve --help` 和 `vllm bench serve --help`。不同发行版的开关名称可能变化。下面显式关闭跨请求前缀缓存，避免影响输入长度对照。按本次核对的 [serve 参数](https://docs.vllm.ai/en/stable/cli/serve/) 和 [bench serve 参数](https://docs.vllm.ai/en/stable/cli/bench/serve/) 编写，未在本机运行。

```bash
vllm serve Qwen/Qwen2.5-0.5B-Instruct --host 127.0.0.1 --port 8000 \
  --max-model-len 2048 --disable-prefix-caching
```

同一台机器另开终端。先用 8 个请求预热，再跑四个条件。固定模型和 64 枚输出，记录有效输入长度和实际生成数。这里的随机数据是压测负载，不能替代质量评测。

```bash
vllm bench serve --model Qwen/Qwen2.5-0.5B-Instruct --dataset-name random \
  --random-input-len 128 --random-output-len 64 --num-prompts 8 --ignore-eos
for length in 128 1024; do
  for c in 1 8; do
    vllm bench serve --model Qwen/Qwen2.5-0.5B-Instruct \
      --dataset-name random --random-input-len "$length" --random-output-len 64 \
      --random-range-ratio 0 --ignore-eos --num-prompts 100 --seed 42 \
      --max-concurrency "$c" --request-rate inf \
      --percentile-metrics ttft,tpot --metric-percentiles 50,95
  done
done
```

再做一个独立实验。把输入构造成共用 768 token 与随机 256 token，即 `--random-prefix-len 768 --random-input-len 256`，固定其余变量。分别在服务关闭和开启 `--enable-prefix-caching` 时发送完全相同的请求集，分开记录冷启动与已预热的表现。检查缓存命中及排队指标，再比较 TTFT 和 TPOT。不要把前缀缓存和 W09、W12 的单请求 KV 开关混用。[APC 说明](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/) · [压测口径](https://docs.vllm.ai/en/stable/benchmarking/cli/)

如果可用的是昇腾环境，使用配套驱动、CANN 与官方样例，再查 [vLLM Ascend Quick Start](https://docs.vllm.ai/projects/ascend/en/latest/getting_started/quick_start.html)。把设备、版本和计时口径独立记录。

## 常见卡点

- **找不到 labs/run.py**　在包含 `index.html` 的目录中运行 `python3 labs/run.py 01`，或从本地指南复制含路径命令。
- **第 7 周 Gloo 不可用**　在已激活的 Python 环境检查 `torch.distributed.is_available()` 和 `torch.distributed.is_gloo_available()`。换用带 Gloo 的官方 PyTorch 构建。等待排查时先算 2+6 的手算题，保留真跑为待验收。
- **第 9 或 10 周结果不一样**　先看报告里的 `seed` 和 `base_steps`。运行 `python3 labs/run.py 03` 恢复默认基座，再重跑。输出数值的低位可能随版本与运行环境改变。
- **第 12 周输出异常** 先按 `request`、`input_tokens`、`concurrency`、`run` 四个字段配对。检查 `token_count` 后才比较时间。长输入的文本质量不在这个实验的考核范围内。
- **自测显示尚未动笔**　独立题的空函数是给你写的。先看对应周的题目要求和函数注释，再运行 `python3 labs/check.py 周数`。

[返回总指南](../README.md) · [看一次真实样例](../examples/README.md) · [复盘与验收](../review.md)

本手册及配套实验由 AI 辅助编写并在本机测试。外部引擎命令依据 2026-12-24 可见文档整理。
