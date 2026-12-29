"""Trace scheduling and serving examples to the level of one request."""

import csv
import math

from .drawing import ROOT, Drawing


def draw():
    a = {}
    d = a["engine"] = Drawing(
        "沿编号 7 跟踪请求从排队到本轮批次，执行端发起模型前向，再返回结果。",
        "谁决定 7 号能进这一轮，谁调用模型？",
        "调度器选批次，执行端发起设备计算",
        180,
    )
    d.text(59, 24, "请求队列")
    d.text(180, 24, "本轮批次")
    d.text(302, 24, "模型")
    d.cells(12, 35, 32, [7, 9, 6], "bnn")
    d.arrow(110, 48, 140, 48)
    d.cells(144, 35, 37, [7, 9], "bn")
    d.arrow(221, 48, 255, 48)
    d.node(258, 33, 87, "前向", "v")
    d.arrow(180, 65, 180, 83)
    d.arrow(301, 65, 301, 83)
    d.choice(134, 86, 93, "调度器", "b")
    d.choice(255, 86, 92, "执行端", "v")
    d.path("M302 117V132H61", "g")
    d.arrow(61, 132, 61, 116, "g")
    d.node(11, 86, 106, "返回 7 号", "g", 28, size=13)

    d = a["batch"] = Drawing(
        "第 11 周两槽位例子的前四轮。请求 B 只需一轮，A 要八轮。",
        "B 结束后，C 最早可以在哪轮进来？",
        "连续补位第 2 轮就接 C · 全部 16 → 11 轮",
        178,
    )
    for i in range(4):
        d.text(143 + 58 * i, 24, f"轮 {i + 1}", size=13)
    for j, name in enumerate(["固定批次", "连续补位"]):
        y = 34 + 55 * j
        d.text(55, y + 23, name)
        d.cells(115, y, 58, ["A"] * 4, "b", h=21, size=13)
        d.node(115, y + 23, 55, "B", "v", 21, size=13)
        for i, t in enumerate(["空", "空", "空"] if not j else ["C", "C", "D"]):
            if j:
                d.choice(173 + i * 58, y + 23, 55, t, "g" if t == "C" else "o", 21, size=13)
            else:
                d.node(173 + i * 58, y + 23, 55, t, "n", 21, size=13)

    d = a["prefix"] = Drawing(
        "两次请求只有日期不同，比较日期放开头和放在固定前缀之后。方框表示一段内容。",
        "从左向右找第一处不同。哪里能提前停？",
        "变化的日期放在末尾，前两段就能对齐",
        214,
    )
    for j, label in enumerate(("日期在前", "日期在后")):
        y = 12 + j * 88
        d.text(13, y + 32, label, align="start")
        for i, date in enumerate(("周一", "周二")):
            seq = [date, "规则", "文档"] if j == 0 else ["规则", "文档", date]
            d.cells(91, y + i * 33, 85, seq, "onn" if not j else "nno", h=27, gap=5)
        with d.layer("after"):
            if j:
                d.line(91, y + 67, 256, y + 67, "g", width=4)
            else:
                d.line(89, y - 2, 89, y + 63, "o", width=3)
        with d.layer("before"):
            d.line(91, y + 67, 340, y + 67, "n", dash=True)

    d = a["paged"] = Drawing(
        "两个请求的前九枚 token 相同。每块能放四枚，浅灰色表示不同的后续内容。",
        "竖线按 4 枚分块。最后一块能全共享吗？",
        "9 ÷ 4 得 2 整块，余下 1 枚落在尾块",
        171,
    )
    for i in range(3):
        x = 65 + 94 * i
        d.text(x + 42, 21, f"块 {i + 1}")
        for j in range(2):
            d.cells(x, 30 + 36 * j, 21.5, [""] * 4, "b" if i < 2 else "bnnn", h=26)
        d.choice(x, 101, 83, "可共享" if i < 2 else "尾块", "g" if i < 2 else "o", 26, size=13)
    for i in range(2):
        d.text(13, 49 + i * 36, "请求" + "甲乙"[i], align="start", size=13)
    d = a["async"] = Drawing(
        "连续发起两轮有效工作。每列表示一个调度时刻，下面是当时能收回的上轮结果。",
        "第二轮的结果在何时回到主机？",
        "第二次提交后还需排空，才能收齐两轮",
        171,
    )
    for i, t in enumerate(["第 1 轮", "第 2 轮", "排空"]):
        d.text(115 + i * 94, 23, t)
    for j, t in enumerate(("提交", "回收")):
        d.text(36, 53 + 57 * j, t)
    d.cells(72, 35, 94, ["工作 1", "工作 2", "—"], "bbn", h=28, gap=8)
    d.cells(72, 92, 94, ["—", "结果 1", None], "ngg", h=28, gap=8)
    d.choice(260, 92, 86, "结果 2", "g", 28)
    d.arrow(115, 64, 209, 90, "b")
    with d.layer("after"):
        d.arrow(209, 64, 303, 90, "g")

    d = a["split"] = Drawing(
        "预填充和解码使用两个设备池。跟踪同一请求的状态在两池之间如何交接。",
        "解码端接到请求号，是否还缺上下文？",
        "两池要交接请求信息和可用的 KV 状态",
        184,
    )
    d.node(14, 40, 94, "预填充池", "b", 50)
    d.node(253, 40, 94, "解码池", "g", 50)
    d.text(61, 23, "读提示", "b")
    d.text(300, 23, "连续生成", "g")
    d.arrow(111, 51, 249, 51, "v")
    d.text(180, 41, "请求信息", "v")
    d.arrow(111, 81, 249, 81, "v")
    d.choice(124, 92, 111, "KV 状态", "v", 30, ask="还要交接？")
    return a


def request_sample():
    """The exact grouping and nearest-rank convention in the W12 capstone."""
    with (ROOT / "examples/w12/w12-cached-raw.csv").open(encoding="utf-8") as f:
        return [
            row
            for row in csv.DictReader(f)
            if (row["run"], row["input_tokens"], row["concurrency"]) == ("1", "64", "4")
        ]


def serving():
    a = {}
    d = a["deploy"] = Drawing(
        "把同一个输入送入新版本的直接调用和线上服务，再核对版本号和响应。",
        "权重写到磁盘后，旧服务会自动换版本吗？",
        "核对已加载版本，再用同一请求比输出",
        175,
    )
    d.node(13, 52, 74, "工单 7", "n", 33)
    for i, label in enumerate(("直接调用", "重启服务")):
        y = 15 + i * 73
        d.arrow(90, 68, 122, y + 16)
        d.node(126, y, 96, label, "bv"[i])
        d.arrow(225, y + 15, 246, y + 15)
        if i:
            d.choice(249, y, 100, "v2 · B1", "g", ask="版本 · 输出")
        else:
            d.node(249, y, 100, "v2 · B1", "g")
    d.line(299, 47, 299, 86, "g", dash=True)
    d.text(211, 73, "同一输入", size=13)
    d = a["http"] = Drawing(
        "示意一段 SSE 事件流。先发角色，再发两个 token ID，末尾才是完成事件。",
        "四个事件中，哪一个才携带首枚 token？",
        "角色事件不计，id = 0 仍是一枚有效词元",
        168,
    )
    for i, t in enumerate(("role", "id = 0", "id = 4", "done")):
        x = 15 + i * 85
        d.node(x, 19, 75, t, "nbbn"[i])
        d.line(x + 37, 49, x + 37, 77)
        d.dot(x + 37, 77, "nbbn"[i])
        name = ["角色", "首枚", "次枚", "结束"][i]
        d.choice(x, 89, 75, name, "ngbn"[i], 27)
    d.arrow(13, 77, 346, 77)
    d = a["ttft"] = Drawing(
        "教学时钟以毫秒计。客户端在 0 发请求，5 收到角色信息，20 收到第一枚 token。",
        "从发请求开始，计时应在哪个点停？",
        "TTFT = 20 − 0 = 20 ms，忽略角色事件",
        169,
    )
    d.arrow(25, 65, 335, 65)
    for x, n, t, c in [(34, 0, "发出", "n"), (104, 5, "角色", "n"), (314, 20, "首枚", "g")]:
        d.dot(x, 65, c)
        d.text(x, 31, t, c)
        d.text(x, 53, f"{n} ms", c, 13)
    with d.layer("after"):
        d.path("M34 74V87H314V74", "g")
        d.text(176, 112, "首枚等待 20 ms", "g", 16)
    with d.layer("before"):
        d.node(107, 88, 146, "5 ms 或 20 ms？", "n", dash=True)
    d = a["tpot"] = Drawing(
        "示意五枚 token 的到达时刻，依次为 10、14、20、23 和 30 毫秒。",
        "数的是点，还是相邻两点之间的间隔？",
        "TPOT = (30 − 10) ÷ 4 = 5 ms",
        160,
    )
    d.line(38, 61, 318, 61, "b", width=2)
    for i, t in enumerate([10, 14, 20, 23, 30]):
        x = 38 + 14 * (t - 10)
        d.dot(x, 61, "b", 5)
        d.text(x, 37, t, "b")
    for x, y in zip([10, 14, 20, 23], [14, 20, 23, 30], strict=True):
        with d.layer("after"):
            a1 = 38 + 14 * (x - 10)
            a2 = 38 + 14 * (y - 10)
            d.path(f"M{a1 + 3} 73v8H{a2 - 3}v-8", "g")
            d.text((a1 + a2) / 2, 102, f"{y - x}", "g", 14)
    with d.layer("before"):
        d.text(180, 101, "到达时刻 · 单位 ms", size=13)

    rows = request_sample()
    row = next(x for x in rows if x["request"] == "31")
    ttft = float(row["ttft_ms"])
    queue = float(row["queue_ms"])
    d = a["queue"] = Drawing(
        "W12 第 1 轮、输入 64、并发 4、开启缓存。取请求 31 的客户端首字与服务端排队时长。",
        "同一请求的排队时长占首字等待的多少？",
        f"约 {100 * queue / ttft:.0f}% 花在排队，余量还含传输等工作",
        177,
    )
    d.text(180, 24, "W12 · 请求 31 的首字时间")
    d.line(24, 53, 336, 53)
    d.text(180, 46, f"TTFT  {ttft:.3f} ms", "b")
    size = 312 * queue / ttft
    d.node(24, 64, size - 3, f"排队 {queue:.3f} ms", "o", 35)
    d.node(24 + size, 64, 312 - size, "其他", "b", 35)
    d.choice(88, 106, 184, f"余量约 {ttft - queue:.3f} ms", "g", 27, ask="还剩多少时间？")
    d = a["throughput"] = Drawing(
        "DeepInfer 两行教学数据，固定草稿接受率为 40%。分别比较每用户速度和每卡吞吐。",
        "同一列向下比较，两个指标方向相同吗？",
        "每用户 60 → 45，每卡 240 → 360",
        181,
    )
    for x, t in [(56, "请求数"), (170, "每用户"), (294, "每卡")]:
        d.text(x, 22, t)
    for j, (n, per, gpu) in enumerate([(8, 60, 240), (16, 45, 360)]):
        y = 33 + j * 43
        d.node(15, y, 82, n, "n")
        for i, t in enumerate([per, gpu]):
            x = 115 + 123 * i
            if j:
                d.choice(x, y, 108, [f"{t} ↓", f"{t} ↑"][i], "og"[i])
            else:
                d.node(x, y, 108, t, "b")
    d.text(180, 133, "模拟 · 接受率 40% · 单位 token/s", size=13)
    d = a["p95"] = Drawing(
        "W12 开启缓存的第一轮，输入 64 枚、并发 4，共 64 条请求。按两列分别排序并取第 61 条。",
        "两个第 61 名，是同一条请求吗？",
        "首字看 31 号，排队也要读 31 号的同行值",
        195,
    )
    d.text(180, 21, "W12 第 1 轮 · 输入 64 · 并发 4 · 单位 ms", size=13)
    for x, t in [(53, "请求号"), (166, "首字"), (289, "排队")]:
        d.text(x, 50, t)
    for i, field in enumerate(["ttft_ms", "queue_ms"]):
        picked = sorted(rows, key=lambda r: float(r[field]))[math.ceil(0.95 * len(rows)) - 1]
        y = 59 + i * 45
        d.choice(15, y, 78, picked["request"], "bv"[i], 32)
        for j, metric in enumerate(["ttft_ms", "queue_ms"]):
            d.node(
                111 + j * 123,
                y,
                108,
                f"{float(picked[metric]):.3f}",
                ("bv"[j] if i == j else "n"),
                32,
                edge=i == j,
            )
    d.text(179, 154, "描边值为各列的 P95", size=12)
    d = a["monitor"] = Drawing(
        "客户端、引擎和设备上的片段来自不同请求。用同一请求编号找一条完整路径。",
        "从 7 号请求出发，逐行找它在哪里",
        "按请求 ID 对齐，区分排队、计算与回传",
        180,
    )
    for j, (name, event) in enumerate(
        [("客户端", "首字慢"), ("引擎", "排队久"), ("设备", "计算短")]
    ):
        y = 10 + 45 * j
        d.text(12, y + 19, name, align="start")
        for i, num in enumerate([[7, 4, 9], [4, 7, 9], [9, 4, 7]][j]):
            if num == 7:
                with d.layer("before"):
                    d.node(
                        72 + 92 * i,
                        y,
                        86,
                        f"#{num} {event}",
                        "b" if j == 0 else "n",
                        30,
                        size=13,
                    )
                with d.layer("after"):
                    d.node(72 + 92 * i, y, 86, f"#{num} {event}", "g", 30, size=13, edge=True)
            else:
                d.node(72 + 92 * i, y, 86, f"#{num}", "n")
    with d.layer("after"):
        d.arrow(115, 41, 207, 54, "g")
        d.arrow(207, 86, 299, 99, "g")
    d = a["autoscale"] = Drawing(
        "副本从申请资源、加载、预热到可用有时间差，期间队列可能继续增长。",
        "何时发起扩容？何时才真的增加处理能力？",
        "新副本完成预热后，队列才可能开始回落",
        179,
    )
    d.chain(11, ["申请", "加载", "预热", "就绪"], "nbvg", gap=16, size=13)
    d.text(15, 72, "队列长度示意", align="start", size=13)
    for i, h in enumerate([8, 13, 18, 23, 31, 39, 46, 52, 60, 67, 72, 77, 68, 54, 36, 21]):
        if i < 12:
            d.box(15 + i * 21, 133 - h, 16, h, "o", r=2)
        else:
            with d.layer("after"):
                d.box(15 + i * 21, 133 - h, 16, h, "g", r=2, solid=True)
    d.line(264, 44, 264, 136, "g", dash=True)
    return a
