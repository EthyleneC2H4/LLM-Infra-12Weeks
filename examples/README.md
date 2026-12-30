# 样例结果与读表练习

[总指南](../README.md) · [实验命令](../labs/README.md) · [第 12 周](../weeks/12.md)

**[图解配套记录](../topics.md)**　例如[两个空格的分词对照](w01/qwen-spaces.json)来自 [Qwen 探针](../labs/qwen_probe.py)对同一分词器的两次调用。两行分别传入一个和两个空格，未加特殊词元。知识卡里的“图中记录”可直接定位到原始读数。图中的简化算例用于解释机制，不能当作真实设备性能。

这些是 AI 助手在测试用 Apple M2、16 GB Mac 上执行得到的参考记录。模型主要计算使用单个 CPU 线程，Python 3.12.0，PyTorch 2.11.0。第 7 周实际启动两个 Gloo 进程，第 12 周包含 HTTP 和客户端线程。计时随机器状态改变。请先写下自己的猜测再展开结果。

**[前沿系统精读](../Frontier.md)**　[18 组教学输出](frontier/cases.json)由[机制实验](../labs/frontier.py)生成。数值是用于理解算法的设定，不是论文原始跑分。论文的模型、设备、对照和指标见各节的原文链接。

**[Qwen 小模型实战](../Qwen.md)**　用完整官方权重和合成工单跑出的五组开发集报告。[原模型](qwen/base.json) · [无标签继续训练](qwen/lm.json) · [LoRA 监督微调](qwen/sft.json) · [DPO](qwen/dpo.json) · [在线奖励更新](qwen/rl.json)。`train.seconds` 只含训练，`metrics` 使用相同的 16 条工单。最终验收记录保留在本机。

**[DeepInfer 专题](../DeepInfer.md)**　[20 条命令与输出](deepinfer/walkthrough.json)覆盖九段的主练习。另有[八格滑窗](deepinfer/yoco.json)供第 9 周逐个核对可见位置。最后一条复用[小模型逐请求记录](w12/w12-cached-raw.csv)，前面的[两条教学 JSONL](deepinfer/teaching.jsonl)为绘图和复算构造。均不能当作 DeepInfer 真机性能。另附[静态调用点](deepinfer/trace.json)及五个无参数例子，分别是[并行](deepinfer/w08.json)、[前缀](deepinfer/w09.json)、[字节数](deepinfer/w10.json)、[接受率](deepinfer/w11.json)、[吞吐量](deepinfer/w12.json)。

## 昇腾训推实战的证据

[实战指南](../Ascend.md) · [21 组对照数据](ascend/cases.json) · [计算方法](../labs/ascend.py)

- **迁移与双进程**　[同设备基线及两种故障注入](ascend/device.json)只验证比较方法。[Gloo 规约](ascend/gloo.json)在 CPU 上使用 FP32，2 与 6 条样本分别求均值后按样本数加权。等待时间线另用给定到达时刻模拟。
- **服务指标**　从 [W12 每条请求](w12/w12-cached-raw.csv)和[各轮窗口](w12/w12-cached-summary.csv)复算。固定 64 枚输入与 5 枚输出，3 轮各 64 条，最近秩 P99 取排序后第 191 条。开关只控制请求内缓存。[关闭缓存的逐条记录](w12/w12-plain-raw.csv)和[汇总](w12/w12-plain-summary.csv)分开保留。
- **真实 Qwen**　[两条共享前缀的请求](ascend/qwen-prefix.json)由 [ascend_prefix.py](../labs/ascend_prefix.py) 在 4 个 CPU 线程、FP32 下交替测量。仅计模型前向，先独立建立前缀并预热一轮。读回带宽、固定开销和 PD 交接是模拟条件。模型路径与权重不随仓库分发。
- **EvalScope**　[1.16.0 客户端与服务端摘要](ascend/evalscope.json)来自[本地流式实验](../labs/ascend_bench.py)。每组独立预热后测 6 次，报告客户端均值和服务端逐次等锁、锁内首枚时间。记录按服务端执行顺序排列，不按请求 ID 与客户端逐条配对。结果只验证链路和计时边界，不代表生产容量。
- **算子和后训练**　尾块在 Python 列表的预留区中模拟。RLOO 用同一个 longer 检查点的[三种温度](../Qwen.md#board)原始记录，按组内奖励不同的组数重算实际更新次数。没有在此执行异步训练。

上述案例都没有使用真实 NPU、HCCL 集群或生产推理服务。对外分享只保留合成或经许可公开的记录，个人实验放在 `results/`。

## 可以先核对这 5 个现象

| 观察 | 本机结果 | 怎样理解 |
|---|---|---|
| [同一批训练](w02/w02-base.json) 与 [学习率为零](w02/w02-freeze.json) | 60 步后固定训练批 8/8 整串正确，留出 32 条为 0/32。学习率为零时梯度仍非零。 | 能更新参数和能推广到新数据是两件需要分别验证的事。 |
| [正常恢复](w03/w03-base.json) 与 [重置优化器](w03/w03-noopt.json) | 默认连续与恢复分支的参数最大差为 0，重置优化器后约 0.145。两条终点的验证集整串正确率都为 1。 | 只验正确率会漏掉训练轨迹偏移。此处是固定 CPU、小语料和固定步数。 |
| [倒序 rank 8](w04/w04-base.json) 与 [rank 2](w04/w04-r2.json) | 低秩可训练参数 4,608 与 1,152，倒序正确率为 53.125% 与约 1.56%。 | 这一次实验任务冲突，原任务也会受影响。无法据此确定更大模型的最佳 rank。 |
| [4+4](w07/w07-base.json) 与 [2+6](w07/w07-unequal.json) | 非等分时未加权最大误差约 0.0627，带权后约 3.73 × 10⁻⁸。 | 两个 rank 同步完成仍可能与全局按 token 平均的目标不同。 |
| [缓存对照](w09/w09-base.json) 与 [真实分词](w01/qwen-tokenizer.json) | 小模型 5 次带缓存的输入长度为 6、1、1、1、1。Qwen 原始中文句子切成 6 枚，按配置推算 16 位 KV 每枚 12 KiB。 | 先检查等价性与长度，再估容量。表中 Qwen 缓存值由配置推算。另见[实际测量缓存](../Qwen.md#1)。 |

## 真实语言模型的两个训练快照

[EleutherAI Pythia-14M](https://huggingface.co/EleutherAI/pythia-14m) 的两个训练快照在同一段 48-token 英文上测试。平均交叉熵从 11.1692 降至 4.0298。后者缓存与完整路径 FP32 最高分 token 一致，最大 logits 差约 0.00478，超出原定容差。使用双精度模型张量复算后差值降到约 3.38 × 10⁻¹⁴。样本仅用于教学与数值诊断。[快照与数值记录](w03/pythia.json) · [复跑说明](../labs/README.md)

[题解索引](../solutions/README.md) · [结业报告与追加实验](../solutions/capstone.md)

## 压测结果

配对 768 个请求，输出不一致 0 个。每组 64 条，表内为 3 轮各项指标的中位数。时间单位为 ms，吞吐单位为输出 token/s。

| 输入 | 并发 | KV | TTFT P50 | TTFT P95 | TPOT P50 | TPOT P95 | 排队 P95 | 吞吐 |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 6 | 1 | 开 | 0.6787 | 0.7338 | 0.1881 | 0.2107 | 0.0048 | 3289.6 |
| 6 | 1 | 关 | 0.6905 | 0.7652 | 0.2267 | 0.2530 | 0.0052 | 2956.3 |
| 6 | 4 | 开 | 4.6086 | 4.9429 | 0.2088 | 0.2393 | 3.8312 | 3580.2 |
| 6 | 4 | 关 | 5.0353 | 5.3899 | 0.2547 | 0.2972 | 4.2412 | 3197.9 |
| 64 | 1 | 开 | 0.8439 | 0.9366 | 0.1995 | 0.2142 | 0.0052 | 2880.4 |
| 64 | 1 | 关 | 1.1637 | 1.3960 | 0.3940 | 0.4286 | 0.0042 | 1764.1 |
| 64 | 4 | 开 | 5.4110 | 5.7168 | 0.2070 | 0.2295 | 4.3730 | 3134.3 |
| 64 | 4 | 关 | 7.1688 | 7.4235 | 0.4411 | 0.4745 | 6.0662 | 2196.7 |

[开启缓存的逐轮统计](w12/w12-cached-summary.csv) · [关闭缓存的逐轮统计](w12/w12-plain-summary.csv)

**先看质量控制。** 这是 2 种缓存 × 2 种输入长度 × 2 档并发 × 3 轮 × 每组 64 条，共 1,536 次有记录的请求，预热不计。可直接打开[开启缓存的原始行](w12/w12-cached-raw.csv)与[关闭缓存的原始行](w12/w12-plain-raw.csv)，对照相同的轮次、长度、并发与请求编号。每次 5 枚有效输出。[复算脚本](../labs/compare.py)

**举一组例子。** 同为 64 枚输入且开启缓存时，并发 1 升到 4，输出吞吐从约 2,880 增到 3,134 token/s，TTFT P95 从约 0.94 ms 升到 5.72 ms。服务端锁等待 P95 同时由约 0.005 ms 增到 4.37 ms。值得进一步检验排队的影响。不能把两个 P95 直接相减当作同一请求的耗时分解。[逐轮数据](w12/w12-cached-summary.csv)

**解释边界。** 本实验的模型每次只执行一个请求，缓存是请求内的 K/V。长输入只用于测试长度。吞吐包含本机 HTTP 与 Python 线程的成本，不能拿这里的速度外推 GPU、多副本、前缀复用或实际产品容量。[服务实现](../labs/service.py) · [计量方法](../labs/README.md)

## 各周原始记录

| 周 | 基准 | 对照 |
|---|---|---|
| [W01](../weeks/01.md) | [默认输出](w01/w01-base.json) | [zero](w01/w01-zero.json) · [中](w01/qwen-tokenizer.json) · [英](w01/qwen-en.json) · [变式练习](w01/w01-n9000.json) |
| [W02](../weeks/02.md) | [默认输出](w02/w02-base.json) | [freeze](w02/w02-freeze.json) · [低学习率](w02/w02-slow.json) |
| [W03](../weeks/03.md) | [默认输出](w03/w03-base.json) | [alt](w03/w03-alt.json) · [noopt](w03/w03-noopt.json) · [第二组重置](w03/w03-altreset.json) · [预算曲线](w03/budget.json) |
| [W04](../weeks/04.md) | [默认输出](w04/w04-base.json) | [r2](w04/w04-r2.json) · [变式练习](w04/w04-r4.json) |
| [W05](../weeks/05.md) | [默认输出](w05/w05-base.json) | [t64](w05/w05-t64.json) · [CPU 加法](w05/device-cpu.json) · [变式练习](w05/w05-t100.json) |
| [W06](../weeks/06.md) | [16 列采样](w06/w06-t16.json) · [无采样](w06/w06-base.json) | [t7](w06/w06-t7.json) · [图捕获](w06/compile-eager.json) · [编译](w06/compile-inductor.json) · [变式练习](w06/w06-t127.json) |
| [W07](../weeks/07.md) | [默认输出](w07/w07-base.json) | [unequal](w07/w07-unequal.json) · [变式练习](w07/w07-one.json) |
| [W08](../weeks/08.md) | [默认输出](w08/w08-base.json) | [p4](w08/w08-p4.json) · [变式练习](w08/w08-p8.json) |
| [W09](../weeks/09.md) | [默认输出](w09/w09-base.json) | [64 入、5 出](w09/w09-p64.json) · [64 入、8 出](w09/w09-long.json) |
| [W10](../weeks/10.md) | [默认输出](w10/w10-base.json) | [four](w10/w10-four.json) · [变式练习](w10/outlier.json) |
| [W11](../weeks/11.md) | [默认输出](w11/w11-base.json) | [b8](w11/w11-b8.json) · [s3](w11/w11-s3.json) · [短请求优先](w11/w11-sorted.json) |
| [W12](../weeks/12.md) | [默认输出](w12/w12-base.json) | [cached](w12/w12-cached.json) · [plain](w12/w12-plain.json) · [并发 2](w12/w12-pair.json) · [默认原始行](w12/w12-base-raw.csv) · [逐组结果](w12/w12-base-summary.csv) · [变式练习](w12/w12-pair-summary.csv) |

这些记录是课程示例，不代表学习者已经完成验收。学习日志可写在[复盘页](../review.md)。
