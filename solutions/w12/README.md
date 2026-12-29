# W12 · 第一条 SSE 事件是不是首个 token

[回到本周](../../weeks/12.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[部署与服务](../../topics.md#serving)**　[HTTP 服务](../../topics.md#http) · [P95](../../topics.md#p95) · [请求排队](../../topics.md#queue)

## 先猜一次

请求在 0 ms 发出，8 ms 收到角色，40 ms 收到 ID 0，60 与 100 ms 收到另两枚，105 ms 收到结束事件。TTFT 与 TPOT 各是多少？

- A · 8 ms、46 ms
- B · 40 ms、30 ms
- C · 60 ms、40 ms

<details>
<summary>只看提示</summary>

把角色和结束事件划掉。ID 为 0 也有效，三枚 token 之间只有两个间隔。

</details>

<details>
<summary>核对判断</summary>

**B**　角色和结束事件不贡献 token。ID 0 有效，后续有两段间隔，平均为 (100−40)/2。

</details>

## D · 用一趟遍历记住三个量

[参考实现](solution.py) 保留第一枚时间、最近一枚时间和有效数量。收到 `None` 继续，收到数字 0 必须计入。没有有效 token 时抛出异常，只有一枚时 TPOT 为 `None`，不能填成零。相同时间可以对应多枚 token，时钟倒退则提示先检查数据。

```bash
python3 solutions/w12/solution.py
python3 labs/check.py 12 --reference
```

手造另一组事件。发出 20 ms，收到 `(22,0), (22,5), (30,9)`。TTFT 为 2 ms，TPOT 为 4 ms，两个相邻间隔为 0 和 8 ms。均值会掩盖不均匀的流式体验。真实 SSE 若只有文本片段，除非拿到 token 计数与必要的边界信息，否则只能报告片段口径。[服务实现](../../labs/service.py) · [vLLM 指标](https://docs.vllm.ai/en/stable/design/metrics/)

## A 和 B · 故障诊断先分层

| 现象 | 先查什么 | 如何验证 |
|---|---|---|
| TTFT 上升，TPOT 平稳 | 排队、提示处理、冷启动 | 固定输入和缓存，降低并发，看同一批请求的等待变化 |
| 两者都变慢 | 设备压力、长上下文、共享资源争用 | 并发固定，只换输入长度。再看设备侧和执行器时间 |
| 重复前缀第一次慢、后面快 | 跨请求前缀复用和预热 | 明确冷/热轮次、命中块与实际相同前缀长度 |
| 新副本迟迟不接流量 | 设备是否分配、模型卷是否就绪、探针是否成功 | 跟踪 Pod 事件、权重加载和首个探测请求 |

若 prefill 与 decode 分开部署，需要移动与该请求对应的 KV 状态。网络传输、队列、缓存命中和副本就绪速度都可能改变结果。[CNCF 分离部署](https://www.youtube.com/watch?v=XiALpGgNC20) · [可观测性](https://www.youtube.com/watch?v=TFCx-CixBAM) · [扩缩容](https://www.youtube.com/watch?v=BiNeepp_4rg)

## C · 从原始请求还原一行数字

先运行 `python3 labs/compare.py --example` 看八行汇总。再运行下面两行，从**同一轮**抽取同一组中 TTFT 排在第 61 的请求。最后用新并发 2 做补充实验。

```bash
python3 solutions/w12/diagnose.py
python3 solutions/w12/diagnose.py --tag plain
python3 labs/run.py 12 --requests 64 --repeat 3 --concurrency 2 --tag pair
python3 solutions/w12/diagnose.py --folder results --tag pair --concurrency 2
```

[diagnose.py](diagnose.py) 按单条 TTFT 排序，使用 nearest-rank，`ceil(64×0.95)=61`。样例中开启缓存、64 输入、4 并发的第一轮，请求 31 恰在该位置。它的 TTFT 约 5.7169 ms，其中服务端锁等待约 4.4066 ms。最后一枚于请求发出后约 6.5530 ms 到达，故 TPOT 为 `(6.5530−5.7169)/4≈0.2090 ms`。[逐请求日志](../../examples/w12/w12-cached-raw.csv)

分位数相减常常会把两条不同请求混在一起。把第 31 号请求的等待和它自己的 TTFT 放在一行，至少知道测的是谁。

## 第三关 · 提交一页可复核的报告

[完整结业示范](../capstone.md) 给出系统图、八组结果、吞吐复算、可证伪的解释与回滚方案。先拿自己生成的日志填写[空白模板](../../review.md)，再看示范。硬件扩展与共享前缀压测在[实验手册](../../labs/README.md)，读服务目标可配 [JITServe 报告](https://www.usenix.org/conference/nsdi26/presentation/zhang-wei)。

[回到 W12 实验](../../weeks/12.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
