"""Show exactly which positions enter the cache, the request, or the byte count."""

import json

from .drawing import ROOT, Drawing


def draw():
    a = {}
    d = a["sampling"] = Drawing(
        "一张紧急物流工单的正确编码是 B1。第一位只允许 A 至 D，第二位只允许 0 或 1。",
        "受限生成选出了 A1。格式和内容都对吗？",
        "A1 的格式合格，部门选错，正确答案是 B1",
        180,
    )
    d.text(15, 22, "第 1 位 · 部门", align="start")
    d.text(283, 22, "第 2 位 · 紧急度")
    d.cells(17, 35, 43, list("ABCD"), "vnnn")
    d.cells(242, 35, 43, ["0", "1"], "nv")
    d.arrow(38, 63, 119, 105, "v")
    d.arrow(302, 63, 178, 105, "v")
    d.node(112, 107, 70, "A1", "v")
    d.arrow(186, 122, 214, 122)
    d.choice(218, 106, 127, "格式 ✓　部门 ×", "o", 31, ask="检查结果")
    d = a["prefill"] = Drawing(
        "六枚提示一起前向，输出每个位置的一行词表分数。",
        "提示处理完毕，哪行能给出第一枚新词元？",
        "等号位置的分数已经能选出第一枚 4",
        176,
    )
    d.text(12, 29, "提示", align="start")
    d.cells(64, 10, 47, list("^4082="), "bbbbbb", h=29)
    for i in range(6):
        x = 64 + i * 47
        d.arrow(x + 22, 40, x + 22, 55, "b")
        d.node(x, 58, 44, "行 " + str(i + 1), "v", 27, size=13)
    d.text(12, 77, "分数", align="start")
    d.text(210, 124, "首枚输出", align="end")
    d.choice(270, 103, 59, "4", "g")
    with d.layer("after"):
        d.arrow(321, 86, 302, 102, "g")

    d = a["decode"] = Drawing(
        "W09 最后两次前向。第 4 轮选出 2，下一轮读入 2 后才产生它的键和值。",
        "画出选出一枚词和写入缓存之间的路",
        "最后选出结束符就停止，它还没被送回",
        185,
    )
    for x, t in [(109, "读入"), (211, "写入 KV"), (308, "选出")]:
        d.text(x, 22, t)
    for i, (v, out) in enumerate([("8", "2"), ("2", ";")]):
        y = 35 + 58 * i
        d.text(13, y + 20, f"轮 {i + 4}", align="start")
        d.node(73, y, 73, v, "b")
        d.arrow(148, y + 15, 166, y + 15)
        d.node(170, y, 84, "KV(" + v + ")", "v")
        d.arrow(257, y + 15, 275, y + 15)
        d.node(278, y, 63, out, "g" if i == 0 else "o")
    d.path("M310 65V78H109", "g")
    d.arrow(109, 78, 109, 90, "g")
    with d.layer("after"):
        d.text(307, 144, "停止", "o")
    with d.layer("before"):
        d.text(307, 144, "再读？", "n")
    d = a["kv"] = Drawing(
        "W09 的提示为六枚，生成序列为 4、0、8、2 和结束符。每格是一枚词元。",
        "对齐上下两行，找最后一次前向的边界",
        "写入缓存的是 6 + 4 = 10 枚，末枚尚未回送",
        181,
    )
    d.text(112, 22, "输入 6 枚", "b")
    d.text(266, 22, "生成 5 枚", "v")
    d.cells(17, 35, 30, list("^4082=4082;"), "bbbbbbvvvvv", h=29)
    for i in range(10):
        x = 30 + 30 * i
        d.line(x, 66, x, 85, "b" if i < 6 else "g", dash=True)
    d.cells(17, 89, 30, ["KV"] * 6, "b", h=25, size=13)
    with d.layer("before"):
        d.line(330, 66, 330, 85, "n", dash=True)
    for i in range(4):
        d.choice(197 + 30 * i, 89, 27, "KV", "g", 25, size=13)
    d.choice(317, 89, 27, "×", "o", 25)
    d.line(196, 25, 196, 119, "n", dash=True)
    d.text(180, 136, "下排每格存一个位置的键 K 和值 V", size=13)

    d = a["rag"] = Drawing(
        "历史请求含 A、B、C。本次检索得到 B、A、D，三次请求的开头提示相同。",
        "先比第一篇，再看第二篇能否接着用",
        "对齐为 ABD 可复用 AB，仍须保留原排名",
        191,
    )
    for j, (name, seq) in enumerate([("历史", "ABC"), ("检索", "BAD"), ("重排", "ABD")]):
        y = 14 + j * 48
        d.text(37, y + 20, name)
        d.node(69, y, 65, "提示", "b")
        for k, token in enumerate(seq):
            x = 142 + k * 54
            if j == 2:
                d.choice(x, y, 50, token, "g" if k < 2 else "n")
            else:
                d.node(x, y, 50, token, "n" if j == 0 else "v")
        d.text(322, y + 20, "→ 问", size=13)
    with d.layer("after"):
        d.arrow(167, 93, 221, 108, "v")
        d.arrow(221, 93, 167, 108, "v")

    d = a["gqa"] = Drawing(
        "Qwen2.5-0.5B 每层有 14 个查询头。将它们分为两组，各自访问共享的一组 K 和 V。",
        "每个查询头是否都要单独存一份 KV？",
        "14 个查询头共享 2 个 KV 头，容量按 2 算",
        170,
    )
    d.text(180, 23, "14 个查询头  Q")
    for j in range(2):
        x = 14 + j * 172
        c = ["b", "v"][j]
        for i in range(7):
            d.node(x + 23 * i, 34, 20, str(j * 7 + i + 1), c, 23, size=12)
            d.line(x + 10 + 23 * i, 60, x + 79, 86, c, width=1.15)
        d.choice(
            x + 24,
            90,
            110,
            "K" + str(j + 1) + "  +  V" + str(j + 1),
            c,
            30,
            ask="共享哪组？",
            size=13,
        )

    d = a["spec"] = Drawing(
        "顺序验证的简化示例，五枚候选中第三枚未通过，后续依赖了被否决的前缀。",
        "在第 3 枚拒绝，原草稿还能留下几枚？",
        "示例接收前两枚，第三枚由主模型修正",
        176,
    )
    d.text(41, 32, "草稿")
    d.cells(83, 13, 53, list("ABCDE"), "b", h=29)
    for j in range(5):
        x = 108 + j * 53
        d.line(x, 45, x, 64, "n", dash=True)
    d.text(41, 84, "验证")
    d.cells(83, 65, 53, ["✓", "✓", "×", "—", "—"], "ggonn", h=29)
    d.text(41, 125, "保留")
    for i, t in enumerate(["A", "B", "新词", "—", "—"]):
        d.choice(83 + 53 * i, 106, 50, t, "ggvnn"[i], 27)

    d = a["accept"] = Drawing(
        "按固定版 DeepInfer 的统计约定，非空对两侧都包含一枚主模型词元。",
        "先扣除主模型词元，空对直接跳过",
        "草稿接受率 = (3 + 2) ÷ (5 + 5) = 50%",
        192,
    )
    for x, t in [(54, "原始计数"), (179, "草稿数"), (299, "接受数")]:
        d.text(x, 23, t)
    for i, (inpair, total, ok) in enumerate(
        [("6 ∶ 4", "6 − 1", "4 − 1"), ("0 ∶ 0", "跳过", "跳过"), ("6 ∶ 3", "6 − 1", "3 − 1")]
    ):
        y = 35 + 39 * i
        d.node(15, y, 81, inpair, "n" if i == 1 else "b")
        d.arrow(101, y + 15, 126, y + 15)
        d.choice(131, y, 95, total, "n" if i == 1 else "v")
        d.choice(251, y, 95, ok, "n" if i == 1 else "g")

    d = a["swa"] = Drawing(
        "课程固定版本中，可见窗口和推理环容量不同。最大草稿宽度为 5，回退上限为 1。",
        "窗口之外为两轮主模型和一轮草稿留位",
        "128 + 3 × 5 + 1 = 144 槽",
        185,
    )
    d.text(153, 21, "可见窗口 128", "b")
    d.box(18, 34, 288, 28, "b")
    d.box(306, 34, 36, 28, "o", edge=True)
    with d.layer("before"):
        d.text(324, 54, "?", "o")
    with d.layer("after"):
        d.text(324, 54, "16", "o")
    d.path("M306 64L18 93M342 64V93", "o", dash=True)
    d.text(80, 79, "放大预留区", "o", 13)
    for i, t in enumerate(["主 · 5", "主 · 5", "草稿 · 5"]):
        d.node(18 + 91 * i, 96, 86, t, "n" if i < 2 else "v", 32)
    d.choice(291, 96, 51, "+ 1", "o", 32)
    d = a["yoco"] = Drawing(
        "八格缩小示例中，保留末尾五格查询，窗口宽度为三。看最后一个查询能用哪些格子。",
        "色块是两个集合。对齐后找它们的交集",
        "原例保留 140 个查询，144 是环形槽数",
        186,
    )
    for i, (name, row) in enumerate(
        [("位置", "01234567"), ("保留查询", "...QQQQQ"), ("末位窗口", ".....WWW")]
    ):
        y = 9 + i * 35
        d.text(12, y + 18, name, align="start", size=13)
        d.cells(
            84,
            y,
            33,
            [v if v != "." else "" for v in row],
            ["n" if v == "." or not i else "v" if i == 1 else "b" for v in row],
            h=26,
        )
    d.text(12, 132, "交集", align="start")
    d.choice(182, 113, 160, "第 5、6、7 格", "g", 28, ask="哪几格？")
    d = a["context"] = Drawing(
        "每行代表一条请求。蓝条是一次预填充处理的未命中输入，紫色小格是解码轮次。",
        "上面加长输入，下面加长输出。差别在哪？",
        "输入影响预填充，输出还增加逐步解码",
        180,
    )
    for j, (label, read, steps) in enumerate(
        [("基准", 72, 2), ("长输入", 151, 2), ("长输出", 72, 5)]
    ):
        y = 11 + 40 * j
        d.text(12, y + 20, label, align="start")
        d.node(78, y, read, "读提示", "b", 30)
        d.cells(85 + read, y, 35, list(range(1, steps + 1)), "v", h=30)
    with d.layer("after"):
        d.text(204, 141, "数字表示第几轮解码，宽度不代表耗时", size=12)
    return a


def precision():
    a = {}
    d = a["quant"] = Drawing(
        "16 个权重，假设两种格式都另存一个 4 字节的尺度。这里只做紧密打包的字节预算。",
        "对齐比较同样 16 个参数，橙色是尺度",
        "示意占用从 20 B 降到 12 B，仍有尺度开销",
        175,
    )
    for j, (bits, n) in enumerate([(8, 16), (4, 8)]):
        y = 16 + 49 * j
        d.text(28, y + 21, f"{bits} 位")
        d.node(56, y, n * 11, f"权重 {n} B", "b")
        d.node(58 + n * 11, y, 43, "4 B", "o", size=13)
        d.choice(288, y, 60, str(n + 4) + " B", "v")
    d.text(180, 122, "本例每组一个 FP32 尺度，不计其他开销", size=13)
    d = a["scale"] = Drawing(
        "对称 4 位示意，最大正码为 7。两行最大绝对值分别是 1 和 7。",
        "0 到 1 之间，两种方式能落在几个格点？",
        "第一行步长从 1 变为 1/7，另存一份尺度",
        177,
    )
    d.text(180, 21, "4 位对称量化 · 只画第一行的 0 到 1")
    for j, (label, n) in enumerate([("全矩阵", 1), ("按行", 7)]):
        y = 52 + j * 51
        d.text(12, y + 5, label, align="start")
        d.line(84, y, 258, y, "n")
        for i in range(n + 1):
            d.dot(84 + 174 * i / n, y, "b" if j == 0 else "g", 4)
        d.text(84, y + 22, "0", size=12)
        d.text(258, y + 22, "1", size=12)
        d.choice(280, y - 15, 65, "1" if j == 0 else "1 / 7", "b" if not j else "g")
    d = a["outlier"] = Drawing(
        "第 10 周只把第二行峰值从 1 改到 32，比较第一行的平均绝对误差。",
        "第一行没动，它的量化误差会跟着变吗？",
        "W10 · 共享尺度放大了第一行误差",
        181,
    )
    rows = json.loads((ROOT / "examples/w10/outlier.json").read_text())["cases"]
    for x, name in [(66, "第一行 MAE"), (184, "峰值 1"), (294, "峰值 32")]:
        d.text(x, 22, name)
    for j, (label, field) in enumerate(
        [("共享尺度", "per_tensor_mae"), ("逐行尺度", "per_row_mae")]
    ):
        y = 36 + 45 * j
        d.text(25, y + 20, label, align="start")
        d.node(136, y, 95, f"{rows[0][field]:.4f}", "b")
        d.arrow(234, y + 15, 244, y + 15)
        d.choice(247, y, 97, f"{rows[1][field]:.4f}", "o" if j == 0 else "g")
    d.text(180, 134, "第一行的 4 个数始终保持不变", size=13)
    d = a["packing"] = Drawing(
        "每个方框是半个字节，两个紧挨的方框组成一个字节。橙色虚线标出末尾。",
        "15 个半字节，末尾留出的空间够放几位？",
        "60 位占 8 个整字节，余下 4 位",
        166,
    )
    for i in range(8):
        x = 14 + 42 * i
        d.text(x + 19, 27, i + 1)
        d.box(x, 38, 39, 49, "n", edge=True)
        d.box(x + 3, 42, 15, 41, "b")
        if i != 7:
            d.box(x + 21, 42, 15, 41, "v")
        else:
            d.box(x + 21, 42, 15, 41, "o", dash=True)
    d.text(76, 107, "每半格 4 位", size=13)
    d.choice(187, 94, 155, "最后半格留空", "o", 28, ask="最后半格呢？")
    d = a["fp4"] = Drawing(
        "DeepInfer 固定版的 128 维索引向量。每 32 个值用 16 字节码值，另带 1 字节尺度。",
        "码值和尺度分别数完，再相加",
        "4 × (16 + 1) = 68 B / 索引向量",
        180,
    )
    for i in range(4):
        x = 13 + 85 * i
        d.text(x + 39, 22, "32 维")
        d.node(x, 34, 79, "16 B", "b")
        d.node(x, 68, 79, "+ 1 B", "o", 25, size=13)
    d.choice(16, 105, 156, "码值 64 B", "b", 29, ask="码值共几 B？")
    d.choice(188, 105, 156, "尺度 4 B", "o", 29, ask="尺度共几 B？")
    d = a["error"] = Drawing(
        "三种候选的示意分数。两条路径都把候选甲排在第一位，但其他分数可能不同。",
        "只看输出词会漏掉哪一列的误差？",
        "两条路径都选甲，最大绝对差仍有 0.4",
        187,
    )
    for i, col in enumerate("甲乙丙"):
        d.text(126 + 84 * i, 22, col)
    for i, (name, scores) in enumerate(
        [("原路径", ["2.1", "1.6", "0.2"]), ("新路径", ["2.1", "1.2", "0.3"])]
    ):
        y = 32 + i * 39
        d.text(43, y + 20, name)
        d.cells(85, y, 84, scores, "gnn", h=29, gap=6)
    d.text(43, 135, "绝对差")
    for j, t in enumerate(["0", "0.4", "0.1"]):
        d.choice(85 + j * 84, 111, 78, t, "o" if j == 1 else "n")
    return a
