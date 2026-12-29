# W11 · 第 4 个相同的 token 值一整块

[回到本周](../../weeks/11.md) · [全部题解](../README.md) · [独立题](../../labs/my_lab.py) · [完整 Python 文件](solution.py)

**[推理调度](../../topics.md#scheduling)**　[分页缓存](../../topics.md#paged) · [前缀缓存](../../topics.md#prefix) · [连续批处理](../../topics.md#batch)

## 先猜一次

两条请求都长 9 个 token，块长 4。相同前缀从 3 个增加到 4 个，物理块数怎样变化？

- A · 从 6 块降到 5 块
- B · 仍为 6 块
- C · 从 6 块降到 4 块

<details>
<summary>只看提示</summary>

两份相同的完整前缀块合并后，仍需保留其中一份。

</details>

<details>
<summary>核对判断</summary>

**A**　两条序列各要 3 块。共同前缀刚好填满第一块后，两份相同存储可以合并成一份。

</details>

## D · 两次向上取整，一次向下取整

[参考实现](solution.py) 给每个请求独立计费，再把重复统计的完整前缀块扣掉一次。它只刻画可共享的已填满块，忽略淘汰、跨租户隔离和实际引擎的分配策略。

```bash
python3 solutions/w11/solution.py
python3 labs/check.py 11 --reference
```

```text
A   [a b c d] [e f g h] [i j 1 2] [3 4 _ _]
B   [a b c d] [e f g h] [i j 6 7] [8 9 _ _]
       共享       共享       私有       私有
```

共同的 i、j 只有半块。块长 4 时，独立分配 8 块，共用 2 块，实际 6 块，占 24 个槽。改为块长 8 时，独立分配 4 块，共用 1 块，实际 3 块，仍占 24 个槽。**物理块数减半，容量没有减半。** [块长 4](../../examples/w11/w11-base.json) · [块长 8](../../examples/w11/w11-b8.json)

三条应保留的边界测试为 `w11(8,16,8,8) == 2`、`w11(9,9,7,4) == 5`、`w11(1,1,1,4) == 2`。共同长度不得超过较短请求。

## A 和 B · 请求与缓存各走一遍

HTTP 请求进入 API Server，再交给引擎核心。调度器决定本轮要计算的序列与 token 数，KV 管理器找命中块和空闲块，执行器计算，输出按请求 ID 返回。请求独有状态包括已生成的 token 与停止条件。匹配的前缀块可在满足引擎隔离和缓存条件时复用。[vLLM 架构](https://docs.vllm.ai/en/stable/design/arch_overview/) · [前缀缓存](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/)

把“固定系统说明 → 固定工具说明 → 不同问题”排在一起，再让两次输入从不同时间戳开始。后者更早分叉，依赖连续共同前缀的复用机会减少。先在 [nano-vLLM](https://github.com/GeeeekExplorer/nano-vllm/blob/main/nanovllm/engine/scheduler.py) 找 `add → schedule → postprocess`，再在 [KVCacheManager](https://github.com/vllm-project/vllm/blob/main/vllm/v1/core/kv_cache_manager.py) 找 `get_computed_blocks → allocate_slots → free`。释放请求持有的块与清掉所有可复用内容是两个动作。

## C · 把缺口看出来

[默认顺序](../../examples/w11/w11-base.json) 长度为 8、1、2、6、1、2。每轮一个槽最多生成一个 token，空位用点标记。

```text
轮次    01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16
固定    AB A· A· A· A· A· A· A· CD CD ·D ·D ·D ·D EF ·F
连续    AB AC AC AD AD AD AD AD ED F· F·
```

第 2 轮 B 离开，连续策略立即让 C 补位。20 枚输出共花 16 轮或 11 轮，利用率为 62.5% 与 90.9%。A 在两边都到第 8 轮才完成。换成[三槽](../../examples/w11/w11-s3.json)，两种策略分别用 14 和 8 轮。这里的槽位顺序仅为画图，日志用字母表示当轮活动集合。

## 加练 · 找一个连续批处理没有优势的顺序

```bash
python3 labs/run.py 11 --lengths 1,1,2,2,6,8 --tag sorted
```

[重排实测](../../examples/w11/w11-sorted.json) 的前两批都是同时结束，最后一批之后没有等待者。两种策略都用 11 轮，第一枚的平均到达轮次都为 2.33。实际服务不知道未来输出长度，不能直接把这个理想排序搬到线上。进一步看 [FastServe 报告](https://www.usenix.org/conference/nsdi26/presentation/wu-bingyang) 的抢占条件，再对照 [SGLang 缓存分层](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/mem_cache/README.md) 中的索引、内存池与回收。

[回到 W11 实验](../../weeks/11.md) · [全部题解](../README.md) · [自测与验收](../../review.md)
