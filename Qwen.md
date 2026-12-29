# Qwen 小模型实战

[回到总览](README.md) · [完整实验入口](labs/qwen_lab.py) · [官方模型卡](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) · [实测报告](#board) · [租卡指南](#cloud)

快递到哪了，明早出差，现在急需。这条消息应该交给哪个部门，优先级多高？用同一份 Qwen2.5-0.5B-Instruct 在本机接收请求、训练、改进回答，再把选中的版本接回 HTTP 服务。

**四周，每周 6–8 小时**　学完[第 4 周](weeks/04.md)就可以插入，也能在主线结束后独立完成。每周 6 小时完成主练习，每周还附一道可自测的手写题。额外 1–2 小时只改一个变量。主线 48 课和 DeepInfer 进度保持独立。

**怎么走**　[准备](#start) → [第 1 周 · 部署与推理](#1) → [第 2 周 · 继续训练](#2) → [第 3 周 · 监督微调](#3) → [第 4 周 · 在线强化学习](#4) → [比较与验收](#board)。第一次先跑通一条请求，暂时不用租卡。

<a name="start"></a>

## 第一次上手

**[部署与服务](topics.md#serving)**　[模型部署](topics.md#deploy) · [解码策略](topics.md#sampling)

**先试一道题**　用 A 表示账号、B 表示物流、C 表示退款、D 表示发票。普通填 0，紧急填 1。答案只允许两个字符。给开头的工单写一个编码，再揭开答案。

<details>
<summary>核对目标和计分方法</summary>

这条工单的目标为 `B1`。`B0` 类别正确，优先级错误，得 0.5 分。`D0` 两项都错，得 0 分。`答案是 B1` 虽然读得懂，但程序无法直接按两位编码接单，也给 0 分。[判分函数 reward](labs/qwen_practice/task.py)

</details>

**环境已经准备好时，从这里直接开始**　在学习包根目录运行下面两行。如果两个缺失列表都为空，并且能看到 `free` 和 `route`，就直接进入[第 1 周](#1)。新克隆的仓库需要先按下一段安装。若移动了整个学习包，虚拟环境可能需要重建，已经校验的模型文件可以保留。

```bash
.qwen-venv/bin/python labs/qwen_lab.py check
.qwen-venv/bin/python labs/qwen_lab.py infer
```

**第一次用 15 分钟建立环境**　打开克隆或解压后的学习包，在能看到 `index.html` 和 `labs/` 的目录打开终端。起步只需 Python 3.12。第一条命令不联网，能看到三组样本数量和缺少的文件。[检查入口](labs/qwen_lab.py) · [工单 tickets](labs/qwen_practice/task.py)

```bash
python3 labs/qwen_lab.py check
```

另建一个环境，以后直接使用这个环境的 Python，不依赖终端是否激活。下面以 macOS 和 Linux 为例。在本地交互版点“复制含路径命令”会先进入当前学习包。Windows 打开本地页面后会显示 PowerShell 命令。[依赖清单](labs/qwen-requirements.txt) · [云端先看 CUDA 分支](#cloud)

```bash
python3.12 -m venv .qwen-venv
.qwen-venv/bin/python -m pip install -r labs/qwen-requirements.txt
```

**只取一次权重**　`fetch` 取回官方模型文件，约 1 GB，已有文件通过校验就跳过。默认使用 [ModelScope 的 Qwen 仓库](https://modelscope.cn/models/Qwen/Qwen2.5-0.5B-Instruct)，也可在末尾加 `--source hf` 从 [Hugging Face 固定版](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/c89bee90d9f811437d9735454613c35b4a3c4dc8) 获取。两条路径都[逐文件校验](labs/qwen_practice/weights.py)。之后的训练和推理只读本地。

```bash
.qwen-venv/bin/python labs/qwen_lab.py fetch
.qwen-venv/bin/python labs/qwen_lab.py check
.qwen-venv/bin/python labs/qwen_lab.py infer
```

看到 `missing_files`、`missing_packages` 都是空列表，再看 `free` 和 `route` 两个回答。它们不同也很正常。已有完整的固定版权重时，可以跳过 fetch，给模型相关命令加 `--model "模型目录"`。只装过 Ollama、只有 GGUF，或只有[原分词实验](labs/qwen_probe.py)的词表时，请先准备本课的 safetensors 权重。[官方权重文件和校验值](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/c89bee90d9f811437d9735454613c35b4a3c4dc8/model.safetensors)

想先让模型用自然语言说一句话，运行旧实验的真实生成分支。它不带后续练习里的分流规则。[自然语言入口](labs/qwen_probe.py)

```bash
.qwen-venv/bin/python labs/qwen_probe.py --path .models/qwen-0.5b --generate --text "用一句话解释什么是微调。"
```

**把两条分支画在纸上**　LM 和 SFT 都从原模型开始，方便隔离监督信号的差别。RL 和选做的 DPO 各自重新加载同一份 SFT 适配器。模型原件始终只读。

```text
原模型 base ─┬─ 未标注工单 → lm
             └─ 正确回答   → sft ─┬─ 当前策略采样 → rl
                                  └─ 固定偏好对   → dpo
```

默认结果放在 `results/qwen/first/`，每个阶段有一个独立目录。已有结果不会被覆盖。复测用 `evaluate --stage sft` 这类命令。重做可给同一轮的每条命令追加 `--run trial2`，从需要的上游阶段开始。训练报告、下载的权重和本地环境都不提交到 Git。

<a name="1"></a>

## 第 1 周 · 部署与推理

**[部署与服务](topics.md#serving)**　[模型部署](topics.md#deploy) · [解码策略](topics.md#sampling) · [KV Cache](topics.md#kv)

**本周交付**　让原模型接收一条本机 HTTP 请求，保存一份开发集基线。环境与数据 45 分钟，视频与暂停 60 分钟，两种解码 75 分钟，缓存 60 分钟，服务 60 分钟，记录错例 60 分钟。

- [31:00–45:50 · Karpathy 从 logits 到生成循环](https://www.youtube.com/watch?v=l8pRSuU81PU&t=1860s)　[回看 37:02](https://www.youtube.com/watch?v=l8pRSuU81PU&t=2222s)　找出选下一枚 token 的位置。在本地 [predict](labs/qwen_practice/engine.py) 里，哪条路径可以输出解释？<br>[logits](topics.md#logits) · [解码策略](topics.md#sampling)
- [00:00–38:34 · 李宏毅讲 KV Cache](https://www.youtube.com/watch?v=fDQaadKysSA&t=0s)　看到新 token 复用前缀时暂停。打开 [cache_probe](labs/qwen_practice/engine.py)，先猜一遍增量前向会增加多少个位置。<br>[KV Cache](topics.md#kv) · [Decode](topics.md#decode)

**动手**　先给一条消息改优先级，再比较自由生成与受限贪心。`free` 使用整个词表，最多新生成 6 枚 token。`route` 第一步只允许 A–D，第二步只允许 0 和 1，按前一步的实际选择继续。两条路径都用同一份[聊天模板](https://huggingface.co/docs/transformers/v4.57.0/en/chat_templating)，输入见 [prompt_ids](labs/qwen_practice/engine.py)。

```bash
.qwen-venv/bin/python labs/qwen_lab.py infer --text "快递还没到，有空再回。"
.qwen-venv/bin/python labs/qwen_lab.py infer --text "快递还没到，现在急需。"
.qwen-venv/bin/python labs/qwen_lab.py base
```

在 `results/qwen/first/base/report.json` 中看 `format_ok`、`free_exact` 和 `route_exact`。分别统计格式合法、自由输出完全正确、受限路由完全正确的条数。用同一批 16 个问题做比较。[原模型实测](examples/qwen/base.json) · [指标计算 summarize](labs/qwen_practice/task.py)

**缓存实验**　先拿走提示的最后一枚 token，用前面的内容建立缓存，再只送回最后一枚。将最后位置的预测与从头计算对照。[Qwen2 实现](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/models/qwen2/modeling_qwen2.py) · [缓存说明](https://huggingface.co/docs/transformers/v4.57.1/en/kv_cache)

```bash
.qwen-venv/bin/python labs/qwen_lab.py cache
```

**把模型接到本机服务**　先发一次真实 HTTP 请求，检查它与直接调用是否一致。`--smoke` 用空闲端口，检查完自行退出。[服务入口 serve](labs/qwen_practice/service.py)

```bash
.qwen-venv/bin/python labs/qwen_lab.py serve --stage base --smoke
```

<details>
<summary>常驻服务 · 两个终端分别做什么</summary>

在终端 A 运行下面一行，看到 `127.0.0.1:8765` 后保留这个终端。这个单线程服务只供本机练习。

```bash
.qwen-venv/bin/python labs/qwen_lab.py serve --stage base
```

在同一台机器的终端 B 发请求。核对 `stage` 是否为 `base`。结束后回到 A 按 Ctrl+C，释放端口和模型内存。若端口占用，两边都加 `--port 8766`。云上只在同一实例内调用，不用开放公网端口。[HTTP 客户端 request](labs/qwen_practice/service.py)

```bash
.qwen-venv/bin/python labs/qwen_lab.py ask --text "登录密码忘了，今晚之前要用。"
```

</details>

<details>
<summary>核对缓存与第一份基线</summary>

`after = before + 1`。先看 `same_top1`，再看 `max_abs_logit_delta`。最高分词相同不能保证所有分数逐位相同。这份[模型配置](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/c89bee90d9f811437d9735454613c35b4a3c4dc8/config.json)有 24 层、2 个 KV 头，每头 64 维。FP32 时每枚 token 的 K 和 V 张量占 `2 × 24 × 2 × 64 × 4 = 24,576` 字节。16 位时减半。这里只统计张量有效载荷。

[实际缓存记录](examples/qwen/probes.json)中，默认工单的前缀长度从 59 增到 60，CPU 上两个计算路径的最大分数差约为 0.000060，最高分词相同。

基线里自由生成的格式合格数为 0/16，受限路由正确 3/16。受限输出始终格式合法，仍然会分错部门。这个数字只描述本课的提示、解码设置和合成工单。开头那条快递请求在原模型服务上返回 D1，实际目标是 B1。

</details>

**加练 1–2 小时**　固定业务内容，只替换紧急度措辞，编 5 对新工单。找出一对两种解码都分错的例子，解释为什么只改解码不能保证语义正确。

<details>
<summary>手写 1 · 手写两步贪心</summary>

**[推理与缓存](topics.md#inference)**　[解码策略](topics.md#sampling) · [logits](topics.md#logits)

输入四个类别分数和四行紧急度分数。先选类别，再只读该行的两项分数。同分取前者，返回 B1 这样的字符串。试试类别最高分为负的情况。 填写 `results/qwen/my_tasks.py` 中的 `greedy`。下面第一行只在首次使用时创建练习副本，重复执行会保留答案。

```bash
python3 labs/qwen_work.py init
```

保存后用下面的命令自测。只需 Python 标准库，练习副本与模型训练相互独立。[题目 greedy](labs/qwen_practice/starter.py) · [测试用例 check](labs/qwen_work.py) · [完成后看 greedy 参考](labs/qwen_practice/answers.py)

```bash
python3 labs/qwen_work.py 1
```

</details>

**闭卷**　什么情况下格式合格率可以是 100%，正确率却接近随机？写下模型版本、两种解码的结果和一条错例。

<a name="2"></a>

## 第 2 周 · 在未标注文本上继续训练

**[训练优化](topics.md#training)**　[继续训练](topics.md#cpt) · [交叉熵](topics.md#ce) · [有效词元加权](topics.md#weighting)

**本周交付**　训练一个可重载的 LoRA 适配器，回答“更会预测工单文字，是否就能更会分流”。视频与停顿 70 分钟，检查数据 60 分钟，追踪梯度与训练 110 分钟，重载与对照 80 分钟，记录结论 40 分钟。

- [45:50–1:06:14 · Karpathy 训练批次与损失](https://www.youtube.com/watch?v=l8pRSuU81PU&t=2750s)　[回看 52:53](https://www.youtube.com/watch?v=l8pRSuU81PU&t=3173s)　哪一行分数预测下一个 token？读 [encode](labs/qwen_practice/engine.py) 的 lm 分支，找出有没有拼接正确编码。<br>[下一词预测](topics.md#next) · [交叉熵](topics.md#ce)
- [2:14:55–2:46:52 · Karpathy 优化器与梯度累积](https://www.youtube.com/watch?v=l8pRSuU81PU&t=8095s)　[回看 2:34:09](https://www.youtube.com/watch?v=l8pRSuU81PU&t=9249s)　读 [update](labs/qwen_practice/train.py) 的清梯度、反向和更新顺序。这个例子每次更新看几条工单？<br>[优化器](topics.md#optim) · [梯度累积](topics.md#accum)
- [3:23:10–3:28:23 · Karpathy 验证集与采样](https://www.youtube.com/watch?v=l8pRSuU81PU&t=12190s)　对照 [language_loss](labs/qwen_practice/train.py)，说明为什么不同长度的文本要按有效 token 数加权。<br>[有效词元加权](topics.md#weighting) · [模型评测](topics.md#eval)

**动手**　沿用预训练完成的 0.5B 指令模型，只读去掉答案的工单正文。让每个有效位置预测下一个 token，反向传播时只更新注意力里的低秩增量。这是一次小规模继续训练。从随机参数训练的完整循环可回到[主线第 2 周](weeks/02.md)和[第 3 周](weeks/03.md)。[因果语言建模](https://huggingface.co/docs/transformers/en/tasks/language_modeling) · [LoRA 配置 tune](labs/qwen_practice/train.py)

```bash
.qwen-venv/bin/python labs/qwen_lab.py lm
.qwen-venv/bin/python labs/qwen_lab.py evaluate --stage lm
.qwen-venv/bin/python labs/qwen_lab.py compare --stages base lm
```

**检查梯度**　在[训练日志](examples/qwen/lm.json)找 `train.trace` 的第 1 步。`grad_norm` 记录裁剪前的总梯度范数。对照 [update](labs/qwen_practice/train.py) 找到 `clip_grad_norm_`，判断这个梯度是否被裁剪。这个版本每批执行一次优化器更新，不跨批累积。

**比较损失**　在 `lm/report.json` 里看 `dev_nll_before`、`dev_nll_after`。它们是相同开发文本的平均负对数似然，越低表示在这些文本上给正确下一词的平均对数概率越高。然后独立比较路由正确数。不要用词预测损失替代任务验收。[本机训练记录](examples/qwen/lm.json)

<details>
<summary>核对为什么损失下降但分流不变</summary>

默认每批 2 条，6 步接触 12 条训练工单。参考运行的开发集损失从 6.422 降至 6.264，受限正确数仍为 3/16。训练目标从未要求模型把“快递”映射到 B。只有一次运行，不能据此断言继续训练普遍无效。

</details>

**加练 1–2 小时**　只把步数改成 12，比较同一开发集上的末尾损失和两种路由结果。`--run` 隔离输出目录，不会改变训练配方。

```bash
.qwen-venv/bin/python labs/qwen_lab.py lm --steps 12 --run longer
```

<details>
<summary>手写 2 · 合并两个批次的损失</summary>

**[训练优化](topics.md#training)**　[有效词元加权](topics.md#weighting) · [交叉熵](topics.md#ce)

每项是平均损失和有效 token 数。两批分别为 `(2, 1)`、`(4, 3)`，四个 token 合在一起是多少？先写函数，再解释为什么不能直接平均两个损失。 填写 `results/qwen/my_tasks.py` 中的 `token_mean`。下面第一行只在首次使用时创建练习副本，重复执行会保留答案。

```bash
python3 labs/qwen_work.py init
```

保存后用下面的命令自测。只需 Python 标准库，练习副本与模型训练相互独立。[题目 token_mean](labs/qwen_practice/starter.py) · [测试用例 check](labs/qwen_work.py) · [完成后看 token_mean 参考](labs/qwen_practice/answers.py)

```bash
python3 labs/qwen_work.py 2
```

</details>

**闭卷**　写出训练文本、优化目标、可更新参数和验证指标。解释其中哪一项必须改变才能直接教会模型分流。


<a name="3"></a>

## 第 3 周 · 用正确答案微调

**[后训练](topics.md#post)**　[监督微调](topics.md#sft) · [损失掩码](topics.md#mask) · [LoRA](topics.md#lora)

**本周交付**　产出可在新进程独立加载的 SFT 适配器，并分开报告格式、分类和紧急度。视频与停顿 100 分钟，手工检查标签 60 分钟，训练与读日志 90 分钟，重载测试 70 分钟，整理错例 40 分钟。

- [00:00–1:19:55 · Stanford CS336 L15 中期训练与后训练](https://www.youtube.com/watch?v=2oH6PWPrYFo&t=0s)　听到监督样本时暂停。对照 [tune](labs/qwen_practice/train.py)，区分改变监督内容和改变哪些参数可训练。主线第 4 周听过可直接用笔记复述。<br>[监督微调](topics.md#sft) · [LoRA](topics.md#lora)
- [41:10–51:39 · Hugging Face 从代码看 SFT](https://www.youtube.com/watch?v=rNgUoH7Wbv8&t=2470s)　[回看 44:34](https://www.youtube.com/watch?v=rNgUoH7Wbv8&t=2674s)　视频用多轮轨迹，本课缩成一轮工单。打开 [pack](labs/qwen_practice/engine.py)，找出两个写入 `-100` 的位置。<br>[损失掩码](topics.md#mask) · [监督微调](topics.md#sft)

**先手算**　输入由系统规则、用户工单、助手起始标记和正确回答组成。目标为 `B1` 时，假设回答拆成 B、1、结束符三枚 token，模型到底在哪些位置收到监督？

```text
输入   规则和工单   助手开头   B   1   结束符   补齐
标签   -100 …      -100 …    B   1   结束符   -100
```

`-100` 表示该位置的标签不参与损失，提示本身仍然提供上下文。模型会在内部把预测与下一词对齐，所以助手开头最后一枚 token 的输出要预测 B，不能手动再错开一次。[聊天模板练习](https://huggingface.co/learn/smol-course/en/unit1/2) · [SFT 讲义](https://huggingface.co/learn/smol-course/en/unit1/3) · [Qwen2 模型接口](https://huggingface.co/docs/transformers/v4.57.1/en/model_doc/qwen2)

**动手**　照着 [tune](labs/qwen_practice/train.py) 找到 `q_proj`、`v_proj` 和秩 `r=8`。冻结原权重，继续使用第 2 周相同的 LoRA 结构。用示范回答监督，默认 24 步。第 2 周和第 3 周的训练步数、学习率也有差异，观察到的差距不能全部归给标签。[PEFT 实现](https://huggingface.co/docs/peft/v0.20.0/en/package_reference/lora)

```bash
.qwen-venv/bin/python labs/qwen_lab.py sft
.qwen-venv/bin/python labs/qwen_lab.py evaluate --stage sft
.qwen-venv/bin/python labs/qwen_lab.py compare --stages base lm sft
```

重新启动一次推理，确认同一条工单能切换版本。`sft/adapter/` 是增量权重，`sft/report.json` 是评测记录。加载时还需要原模型。[重载代码 load_stage](labs/qwen_lab.py) · [适配器加载接口](https://huggingface.co/docs/peft/v0.20.0/en/package_reference/peft_model) · [SFT 实测](examples/qwen/sft.json)

```bash
.qwen-venv/bin/python labs/qwen_lab.py infer --stage base
.qwen-venv/bin/python labs/qwen_lab.py infer --stage sft
.qwen-venv/bin/python labs/qwen_lab.py serve --stage sft --smoke
```

<details>
<summary>核对 6 个监督位置和 540,672 个可训练参数</summary>

每批两条，每条监督两枚编码和一个结束符，`supervised_tokens` 为 6。Q 投影是 896 → 896，V 投影是 896 → 128。低秩增量每层的参数数为 `8 × (896 + 896 + 896 + 128)`。24 层共有 540,672 个可训练参数。[模型维度](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/c89bee90d9f811437d9735454613c35b4a3c4dc8/config.json)

参考运行的 `format_ok` 为 16，`free_exact` 和 `route_exact` 各为 6。紧急度全对，业务类别只对了 6 条。先从[逐题对照](#board)选一条仍然分错部门的工单，再决定下一步。

</details>

**加练 1–2 小时**　检查“监督内容”这一项。两次都从原模型起步，固定 6 步、学习率、随机种子、每批工单数和 LoRA 结构。输入模板与有效监督 token 数仍不同，把这个限制写进笔记。

```bash
.qwen-venv/bin/python labs/qwen_lab.py lm --run paired --steps 6 --lr 0.0001
.qwen-venv/bin/python labs/qwen_lab.py sft --run paired --steps 6 --lr 0.0001
.qwen-venv/bin/python labs/qwen_lab.py compare --run paired --stages lm sft
```

<details>
<summary>手写 3 · 亲手构造 SFT 标签</summary>

**[后训练](topics.md#post)**　[监督微调](topics.md#sft) · [损失掩码](topics.md#mask)

输入提示 ID 列表、已含结束符的回答 ID 列表、补齐个数。输出等长标签列表。只让模型监督回答和结束符，测试没有补齐的边界。 填写 `results/qwen/my_tasks.py` 中的 `labels`。下面第一行只在首次使用时创建练习副本，重复执行会保留答案。

```bash
python3 labs/qwen_work.py init
```

保存后用下面的命令自测。只需 Python 标准库，练习副本与模型训练相互独立。[题目 labels](labs/qwen_practice/starter.py) · [测试用例 check](labs/qwen_work.py) · [完成后看 labels 参考](labs/qwen_practice/answers.py)

```bash
python3 labs/qwen_work.py 3
```

</details>

**闭卷**　如果客服只看格式，为什么会高估模型？列出可训练参数、每批监督位置数、自由生成正确数和一类常见误判。

<a name="4"></a>

## 第 4 周 · 用可验证奖励更新策略

**[后训练](topics.md#post)**　[可验证奖励](topics.md#rlvr) · [RLOO](topics.md#rloo) · [DPO](topics.md#dpo)

**本周交付**　从上周的 SFT 适配器出发，采样、打分、计算优势、更新权重。重启服务后决定保留哪个版本。视频与停顿 115 分钟，手算奖励 50 分钟，在线学习 80 分钟，逐条对照 65 分钟，验收与部署 50 分钟。

- [00:00–1:15:51 · Stanford CS336 L16 可验证奖励强化学习](https://www.youtube.com/watch?v=dIFAi87Ws4E&t=0s)　把验证器的输入与输出记下来。读 [reward](labs/qwen_practice/task.py)，给格式投机、部分答对和完全答对各写一条测试。<br>[可验证奖励](topics.md#rlvr)
- [06:36–20:51 · Hugging Face 同题多次采样](https://www.youtube.com/watch?v=ztdTed5egrM&t=396s)　[回看 15:05](https://www.youtube.com/watch?v=ztdTed5egrM&t=905s)　找出一轮训练用哪些回答。读 [sample_group](labs/qwen_practice/engine.py)，第二个符号必须依赖哪个已经采出的符号？<br>[在线采样](topics.md#rollout) · [GRPO](topics.md#grpo)
- [20:51–38:36 · Hugging Face 奖励、组内差异和偏好对](https://www.youtube.com/watch?v=ztdTed5egrM&t=1251s)　[回看 28:22](https://www.youtube.com/watch?v=ztdTed5egrM&t=1702s)　如果一组全对或全错，检查 [update](labs/qwen_practice/train.py) 在哪一行跳过了优化器。<br>[DPO](topics.md#dpo) · [GRPO](topics.md#grpo)

**先认清方法**　视频里讲的是 GRPO。这里保留“同题多次采样、验证答案、比较奖励”，实际实现使用留一法基线的 REINFORCE（RLOO）。每条回答是一段两步动作，先抽类别，再抽紧急度。每轮只用当前策略新采的回答更新一次，没有价值网络、KL 惩罚或多轮裁剪。这个小任务可验证策略梯度，不代表开放式长文本推理能力。[RLOO 原论文](https://arxiv.org/abs/2402.14740) · [TRL 的 RLOO 推导](https://huggingface.co/docs/trl/en/rloo_trainer) · [GRPO 对照](https://huggingface.co/docs/trl/en/grpo_trainer)

**动手**　目标是 `B1`。如果采到 `B1、B0、A0`，奖励依次是 1、0.5、0。每个候选的优势等于自己的奖励减去另外两项奖励的平均数。算一遍，再对照 [advantages](labs/qwen_practice/task.py)。

```text
优势     +0.75       0       −0.75
目标     提高概率     暂无偏向   降低概率
```

训练时把两个符号的对数概率相加，乘上优势，取负的组平均作为损失。只有受限策略采出的动作参与这个更新。检查自由回答时依然用完整词表。[reinforce_loss](labs/qwen_practice/train.py) · [在线训练实测](examples/qwen/rl.json)

```bash
.qwen-venv/bin/python labs/qwen_lab.py rl
.qwen-venv/bin/python labs/qwen_lab.py evaluate --stage rl
.qwen-venv/bin/python labs/qwen_lab.py compare --stages base sft rl
```

先在 `rl/report.json` 中看同题候选 `guesses`、奖励 `scores` 和优势 `advantages`，再比较 `steps` 与 `updates`。整组同分时跳过更新，防止优化器继续沿上一步的动量移动。如果没有一次有效更新，先检查同题答案是否有差异，别急着延长训练。

<details>
<summary>加练 1–2 小时 · 从相同 SFT 起点做 DPO</summary>

[回看 DPO 与 GRPO 的区别](https://www.youtube.com/watch?v=ztdTed5egrM&t=2105s)。DPO 直接读一对固定回答。这里用正确编码作 chosen，轮流改错类别或紧急度构造 rejected。先用未更新的 SFT 计算同一对回答的参考分数，随后只更新策略。具体见 [rejected](labs/qwen_practice/train.py)、[pair_scores](labs/qwen_practice/train.py) 和 [dpo_loss](labs/qwen_practice/train.py)。[DPO 文档](https://huggingface.co/docs/trl/en/dpo_trainer) · [DPO 实测](examples/qwen/dpo.json)

```bash
.qwen-venv/bin/python labs/qwen_lab.py dpo
.qwen-venv/bin/python labs/qwen_lab.py compare --stages base lm sft dpo rl
```

第 1 步还没有更新，策略和参考的偏好差相同，损失应接近 `ln(2) = 0.693`。DPO 用完整词表为给定回答打分，RL 在允许的动作中采样。两者训练步数、样本来源和计算量都不同，不能把这次小实验当作算法排名。

</details>

<details>
<summary>手写 4 · 亲手计算优势</summary>

**[后训练](topics.md#post)**　[RLOO](topics.md#rloo) · [可验证奖励](topics.md#rlvr)

输入至少两个候选的奖励列表，返回每项与其余候选均值之差。再试两项同分的输入，检查是否都为零。 填写 `results/qwen/my_tasks.py` 中的 `leave_one_out`。下面第一行只在首次使用时创建练习副本，重复执行会保留答案。

```bash
python3 labs/qwen_work.py init
```

保存后用下面的命令自测。只需 Python 标准库，练习副本与模型训练相互独立。[题目 leave_one_out](labs/qwen_practice/starter.py) · [测试用例 check](labs/qwen_work.py) · [完成后看 leave_one_out 参考](labs/qwen_practice/answers.py)

```bash
python3 labs/qwen_work.py 4
```

</details>

**闭卷**　挑一组真实采样手算优势，写出为什么确实更新过策略。然后比较两个版本的错例，决定部署还是回退。即使 RL 分数下降，也要完成分析。


<a name="board"></a>

## 对照结果与最后验收

**[数据与评测](topics.md#data)**　[模型评测](topics.md#eval) · [对照实验](topics.md#control) · [模型部署](topics.md#deploy)

**先选版本，再开验收集**　这组参考数字来自同一台 Mac 上的 CPU FP32 运行。模型、模板和 16 条开发工单固定。训练和验收各用单独的问题与措辞。数据只服务于本课的小任务，不能推断线上效果。

| 开发集报告 | 格式合格 | 自由生成全对 | 受限路由全对 | 类别正确 | 紧急度正确 |
|---|---:|---:|---:|---:|---:|
| [原模型](examples/qwen/base.json) | 0 | 0 | 3 | 4 | 11 |
| [继续训练](examples/qwen/lm.json) | 0 | 0 | 3 | 4 | 11 |
| [SFT](examples/qwen/sft.json) | 16 | 6 | 6 | 6 | 16 |
| [DPO](examples/qwen/dpo.json) | 16 | 4 | 4 | 4 | 15 |
| [RLOO](examples/qwen/rl.json) | 16 | 4 | 4 | 4 | 15 |

**先看错例**　SFT 把“账号锁住进不去，慢慢来就好”分成 A0，DPO 给出 B0，RL 给出 C0。DPO 和 RL 的总分相同，错误并不相同。RL 的 12 组里第 6、7 组全员同分，实际更新 10 次。最终 16 条开发工单的受限类别都选了 C。默认这组里先保留 SFT 作为本机演示版本。

**自己做一次排查**　先固定学习率和随机种子，只把 SFT 从 24 步延长到 64 步。再从这个新起点执行同样的 RL 练习。先预测类别是否仍会集中在一类，之后用数据判断。

```bash
.qwen-venv/bin/python labs/qwen_lab.py sft --run longer --steps 64
.qwen-venv/bin/python labs/qwen_lab.py rl --run longer
.qwen-venv/bin/python labs/qwen_lab.py compare --run longer --stages sft rl
```

<details>
<summary>核对步数对照，再设计一次采样温度实验</summary>

[64 步 SFT](examples/qwen/longer/sft.json) 的前 24 步与短实验逐项一致。继续到第 64 步后，类别对 14 条、紧急度对 15 条，两项全对 13 条。[从这个起点运行 RL](examples/qwen/longer/rl.json)，前 11 组候选各自同分，只有第 12 组产生更新，开发集仍然答对 13 条。两版仍然都错在第 11、12、16 条。对开头的快递请求，[服务实测](examples/qwen/probes.json)依次给出 D1（原模型）、C1（24 步 SFT）和 B1（64 步 SFT）。

只提高采样温度到 1.6，考察有效更新次数和贪心评测结果。`--from-run longer` 读取同一个 64 步适配器，`--run explore` 另存新结果。两步动作的抽样和对数概率共用同一温度，评测仍保持贪心。[采样实现 sample_group](labs/qwen_practice/engine.py)

```bash
.qwen-venv/bin/python labs/qwen_lab.py rl --from-run longer --run explore --temperature 1.6
.qwen-venv/bin/python labs/qwen_lab.py evaluate --run explore --stage rl
```

[温度 1.6 的实测](examples/qwen/explore/rl.json)中，最后一组从 2 种候选增加到 3 种，但仍只有这一组产生更新，开发集仍为 13/16。先数有几种回答，再数有几种奖励，两者不必相同。

**再做一次压力测试**　把温度调到 3.0，其他条件不变。预期分布更分散，但不保证贪心正确率会上升。[温度 3.0 的实测](examples/qwen/hotter/rl.json)中，第 1、2、10、12 组有更新机会，开发集全对数反而从 13 降到 12。只有 16 个问题，相差一题就会变动 6.25 个百分点。最终选型还需要独立样本和多个随机种子。

```bash
.qwen-venv/bin/python labs/qwen_lab.py rl --from-run longer --run hotter --temperature 3
```

</details>

**最后一次验收**　先锁定你自己的候选版本。下面用默认实验的 SFT 举例。若候选是 RL，把 `sft` 替换为 `rl`。测试阶段将结果写入各自目录的 `test.json`，同一路径只写一次。已经验收过时只运行最后一行。不要根据测试结果继续调参。

```bash
.qwen-venv/bin/python labs/qwen_lab.py evaluate --stage base --split test
.qwen-venv/bin/python labs/qwen_lab.py evaluate --stage sft --split test
.qwen-venv/bin/python labs/qwen_lab.py compare --stages base sft --split test
```

如果候选来自 `longer`，先在该实验中运行 `base --run longer` 保存基线，给这组三条命令和部署命令也加 `--run longer`。启动前按你选定的版本替换参数。返回的 `stage` 应与选择一致。需要回退时改成 `--stage base`，原始权重不受影响。

```bash
.qwen-venv/bin/python labs/qwen_lab.py serve --stage sft --smoke
```

**交付一页小结**　列出模型和阶段、训练数据与步数、两种解码的同集对照、一个成功样本和一个退步样本。最后写明为何选这个版本、如何复现 HTTP 请求、如何切回原模型。[第 12 周部署练习](weeks/12.md#C) · [报告模板](review.md#report)

<a name="cloud"></a>

## 什么时候值得租一张卡

**[GPU 与算子](topics.md#gpu)**　[显存估算](topics.md#memory) · [性能剖析](topics.md#profile)

**先用本机**　这套 LoRA、DPO 和 RLOO 练习能在 CPU 上做。先完成 `check`、`infer`、`serve --smoke` 和一次短训练。查看 `train.seconds`，它只统计训练环节，不包括下载、加载与之后的开发集推理。只有当等待影响迭代，或你要学习全参数更新时，才建议换云端。

<details>
<summary>Apple 芯片本机选项 · 先用 MPS 跑两步</summary>

没有可用 CUDA 时，默认用 CPU，方便和随附样例比较。已验证在一台 16 GB M2 上可以显式选择 [Apple MPS](https://developer.apple.com/metal/pytorch/)，完成缓存、两步 SFT、两步 RL 和本机服务自测。两步只检验能否跑通，不能拿来和 24 步训练比较质量或速度。[MPS 记录](examples/qwen/probes.json)

```bash
.qwen-venv/bin/python labs/qwen_lab.py cache --device mps
.qwen-venv/bin/python labs/qwen_lab.py sft --device mps --steps 2 --run chip
.qwen-venv/bin/python labs/qwen_lab.py rl --device mps --steps 2 --run chip
.qwen-venv/bin/python labs/qwen_lab.py serve --stage rl --device mps --run chip --smoke
```

若设备不支持某个操作，改用 `--device cpu` 和新的实验名。长时间训练前先关闭不用的模型服务，给统一内存留出余量。

</details>

**单卡起点**　建议先用一张 24 GB 显存的 NVIDIA GPU，Linux、Python 3.12 和按时计费的实例。这个容量是为短序列留余量的实践建议，未经本课实卡验证。0.494B 参数若全部用 FP32 更新，权重、梯度和 Adam 的两组统计量粗算约 `494,032,768 × 16 ÷ 2³⁰ ≈ 7.36 GiB`，还需激活、临时张量、缓存和运行时空间。[显存组成](https://huggingface.co/docs/transformers/v4.57.1/en/model_memory_anatomy)

1. **先定上限**　按平台当时的实际报价填每小时费用，先预算 30 分钟排查环境和跑两步。留出上传下载和收尾时间，确认计费粒度、暂停与磁盘规则。学习包不创建实例。
2. **传最少的文件**　云端只需放入 `labs/` 和对应依赖，运行目录是包含 `labs/` 的上一级。不要上传私钥、笔记或无关文件。重新执行 `fetch`，也可以把已核对的 `.models/qwen-0.5b/` 放到相同位置。若从本地 SFT 接着做，另带 `results/qwen/first/sft/` 整个目录，包含报告和适配器。为公平对比，换卡后重测同一批开发问题。
3. **验证 CUDA**　在远程终端运行 `nvidia-smi`，确认驱动与镜像。下面示范 PyTorch 2.11.0 的 CUDA 12.8 安装源，实际按[官方版本表](https://pytorch.org/get-started/previous-versions/)选择兼容构建。把下方 Linux 命令粘贴到云端终端。先进入远端学习包根目录，复制的内容不包含本机路径。
4. **训练后取回产物**　先把 `results/qwen/` 下载到独立目录，检查报告和权重能重载。若只训练 LoRA，可以只带回适配器及对应报告。回收实例前核对存储策略和账单，停止计算后持久存储仍可能收费。参考 [Runpod 实例管理](https://docs.runpod.io/pods/manage-pods) 和[存储生命周期](https://docs.runpod.io/pods/storage/types)。

```bash
python3.12 -m venv .qwen-venv
.qwen-venv/bin/python -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.qwen-venv/bin/python -m pip install -r labs/qwen-requirements.txt
.qwen-venv/bin/python -c "import torch; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0))"
.qwen-venv/bin/python labs/qwen_lab.py fetch
.qwen-venv/bin/python labs/qwen_lab.py sft --device cuda --steps 2 --run probe
```

检查 `peak_allocated_mib`，这是训练过程的 PyTorch 已分配张量峰值，不能直接等同于整卡占用。测通后另开实验名，按第 3、4 周跑完整配方。第 1 周的 HTTP 服务只绑定回环地址，云上可以开第二个远程终端测试。

<details>
<summary>选做 · 从低秩增量换成全参数继续训练</summary>

`full` 在同样的未标注工单上更新全部参数。先比较两步的可训练参数、峰值显存和时间，不比较谁更聪明。两边学习率和数值精度可能不同。完整快照会写到 `full/model/`，请额外留出磁盘空间。原件仍然只读。

```bash
.qwen-venv/bin/python labs/qwen_lab.py lm --device cuda --steps 2 --run memory
.qwen-venv/bin/python labs/qwen_lab.py full --device cuda --steps 2 --run memory
.qwen-venv/bin/python labs/qwen_lab.py evaluate --device cuda --stage full --run memory
```

如果出现显存不足，先停止常驻服务，确认单卡上没有同时加载其他模型。回到 LoRA，必要时减小 RL 的 `--group`，最少取 2。减小训练总步数可以节省时间，通常不能降低单步峰值显存。

</details>

[回到第一条工单](#start) · [回到实测报告](#board) · [实验入口](labs/qwen_lab.py) · [回归测试](tests/test_qwen.py)

本专题由 AI 辅助编写，工单是为教学编造的合成数据。视频选段依据作者章节和课程目录，未完整试听所有原片。常规样例来自实际 Qwen 权重的本地运行。云端命令和显存预算是待实机核对的方案，不包含租卡或消费。
