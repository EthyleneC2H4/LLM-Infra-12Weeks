"""Hand-drawn memory layouts, tiling diagrams, dependency graphs and compute timelines."""

import json

from .drawing import ROOT, Drawing


def draw():
    a = {}
    d = a["memory"] = Drawing(
        "假设设备容量为 16 GB。训练预算按权重 4、梯度 4、优化器 8 和激活 3 GB 示意。",
        "虚线是 16 GB 容量，哪些部分会越界？",
        "示意合计 19 GB，尚未计入临时张量",
        187,
    )
    d.text(280, 18, "16 GB", "o")
    d.text(15, 31, "只加载权重", align="start")
    d.node(15, 41, 65, "4 GB", "b", 25)
    d.text(15, 88, "训练时还需", align="start")
    for x, w, t, c in [
        (15, 65, "权重 4", "b"),
        (81, 65, "梯度 4", "v"),
        (147, 131, "优化器 8", "g"),
    ]:
        d.node(x, 99, w, t, c, 32, size=13)
    d.choice(280, 99, 50, "激活 3", "o", 32, size=13)
    d.line(279, 24, 279, 142, "o", dash=True)

    d = a["intensity"] = Drawing(
        "教学例子中计算量保持在 120 FLOP。两次读写分别为 60 和 30 字节。",
        "分子不动，分母缩小一半",
        "2 → 4 FLOP/B。强度翻倍，速度仍需测量",
        180,
    )
    d.text(70, 22, "计算量")
    d.text(184, 22, "读写量")
    d.text(299, 22, "强度")
    for j in range(2):
        y = 35 + j * 55
        d.node(12, y, 104, "120 FLOP", "v", 34)
        d.text(130, y + 22, "÷", size=18)
        d.node(145, y, 80, ["60 B", "30 B"][j], "b", 34)
        d.line(145, y + 40, 145 + [80, 40][j], y + 40, "b", width=3)
        d.text(243, y + 22, "=", size=17)
        d.choice(261, y, 83, ["2", "4"][j], "g", 34)
    d = a["cuda"] = Drawing(
        "每个线程处理一个元素。八个线程块各有 128 个线程，最后一块从下标 896 开始。",
        "最后一个有效下标是 1,002。再往后呢？",
        "尾块 107 个有效，另 21 个必须跳过",
        182,
    )
    d.text(15, 21, "块号 · 每块 128 线程", align="start")
    d.cells(15, 32, 42, range(8), "bbbbbbbo", h=27)
    d.path("M327 60V70H177V80", "o")
    d.node(15, 82, 270, "下标 896–1,002", "g", 30)
    d.choice(287, 82, 58, "21", "o", 30)
    d.text(15, 134, "最后一块", align="start", size=13)
    d.text(344, 134, "线程下标到 1,023", "o", 13, align="end")
    d = a["tile"] = Drawing(
        "三次计算都要读取相同的数据块。对比每次从显存取回和先放入片上存储。",
        "看蓝色路径，哪种方案搬得更少？",
        "示意中从显存读 3 次变成 1 次，计算仍做 3 次",
        184,
    )
    d.text(54, 23, "显存")
    d.text(176, 23, "片上存储")
    d.text(299, 23, "计算")
    for i, y in enumerate((35, 95)):
        d.node(15, y, 77, "块 A", "b", 40)
        for j in range(3):
            d.node(265 + 29 * j, y + 6, 25, j + 1, "v", 28)
        if not i:
            for j in range(3):
                d.arrow(97, y + 9 + 11 * j, 259, y + 9 + 11 * j, "b")
        else:
            d.arrow(97, y + 20, 134, y + 20, "b")
            d.choice(139, y + 3, 80, "复用 A", "g", 34)
            with d.layer("after"):
                for j in range(3):
                    d.arrow(221, y + 20, 259, y + 9 + 11 * j, "g")

    d = a["softmax"] = Drawing(
        "在线归一化时，分子是未归一化的加权和，分母是权重和。两者都用同一基准。",
        "用自然指数，新旧基准之差为 3",
        "两边都乘 exp(−3) ≈ 0.0498，旧比值不变",
        179,
    )
    d.node(13, 9, 128, "旧基准 2", "b")
    d.arrow(146, 24, 210, 24)
    d.node(216, 9, 131, "新基准 5", "v")
    for j, t in enumerate(["旧分子", "旧分母"]):
        y = 52 + j * 46
        d.node(20, y, 81, t, "n")
        d.text(118, y + 21, "×", size=17)
        d.choice(136, y, 106, "exp(2 − 5)", "g")
        d.arrow(248, y + 15, 266, y + 15)
        d.text(308, y + 20, ["换算分子", "换算分母"][j], size=13)
    d.line(18, 90, 242, 90)

    d = a["flash"] = Drawing(
        "W06 将 127 个查询全部保留，沿键所在的列每次取 16 列。右侧是跨块保留的行状态。",
        "一块用完后，下一块需要继承什么？",
        "W06 · 最大分数块 127 × 16 = 2,032 个数",
        184,
    )
    d.text(86, 21, "127 × 127 分数矩阵", size=13)
    for i in range(8):
        d.box(19 + i * 17, 32, 15 if i < 7 else 14, 90, "b" if i == 2 else "n", r=2)
    for j in range(1, 5):
        d.line(19, 32 + 18 * j, 152, 32 + 18 * j, "", width=1)
    d.text(86, 139, "每次只处理一块", "b", 13)
    d.arrow(154, 76, 187, 76, "b")
    d.text(268, 21, "每行跨块保留")
    for i, label in enumerate(["当前基准", "归一化分母", "加权输出累加值"]):
        d.choice(193, 30 + 37 * i, 150, label, "g", 30, ask="状态 " + str(i + 1))
    d = a["profile"] = Drawing(
        "示意同一操作的第一次执行和预热后执行。每个时间段都在相同计时边界内。",
        "先拆分时间段，再比较相同范围",
        "异步计时应等设备完成，别只量提交",
        173,
    )
    for j, (label, x) in enumerate([("首次", 90), ("热身后", 0)]):
        y = 13 + j * 50
        d.text(13, y + 21, label, align="start")
        if x:
            d.node(74, y, x - 2, "初始化", "o", 33)
        d.node(74 + x, y, 61, "拷贝", "b", 33)
        d.node(137 + x, y, 95, "算子", "g", 33)
        d.line(235 + x, y - 4, 235 + x, y + 37, "v", dash=True)
    d.arrow(76, 118, 325, 118)
    with d.layer("after"):
        d.text(198, 113, "完成后再停表", "v", 13)
    with d.layer("before"):
        d.text(198, 113, "在哪里停表？", "n", 13)

    r = json.loads((ROOT / "examples/w06/compile-inductor.json").read_text())
    d = a["compile"] = Drawing(
        "W06 的 CPU Inductor 记录，首次调用与预热后计时。图中框宽表示阶段，不表示耗时。",
        "W06 · 首次调用里还包含哪些工作？",
        "首次约 6.13 秒，热身后约 0.36 毫秒",
        174,
    )
    d.text(48, 28, "首次")
    d.node(89, 9, 99, "捕获与编译", "o", 30, size=13)
    d.arrow(190, 24, 209, 24)
    d.node(212, 9, 58, "执行", "g")
    d.text(310, 29, f"{r['first_ms'] / 1000:.2f} s", "o")
    d.text(48, 79, "热身后")
    d.choice(89, 60, 99, "复用内核", "b", 30, ask="仍需编译？", size=13)
    d.arrow(190, 75, 209, 75)
    d.node(212, 60, 58, "执行", "g")
    d.text(310, 80, f"{r['warm_ms']:.2f} ms", "g", 13)
    d.text(180, 119, "CPU · 同样输入，分开记两次时间", size=13)
    d = a["graphs"] = Drawing(
        "示意一组重复执行的内核。普通路径由主机逐个发起，捕获后可整图回放。",
        "比较主机提交次数，设备工作有没有消失？",
        "一次回放替代逐个提交，三个内核仍执行",
        193,
    )
    for i, (label, c) in enumerate([("逐个发起", "b"), ("捕获后回放", "v")]):
        y = 10 + 78 * i
        d.text(15, y + 16, label, align="start", size=13)
        if i == 0:
            d.cells(113, y, 78, ["提交", "提交", "提交"], "b", h=25)
            for j in range(3):
                d.arrow(150 + 78 * j, y + 26, 150 + 78 * j, y + 37, "b")
        else:
            d.choice(113, y, 231, "一次回放", "v", 25)
            d.arrow(228, y + 26, 228, y + 37, c)
        d.text(16, y + 57, "设备", align="start")
        d.cells(113, y + 40, 78, ["核 1", "核 2", "核 3"], "g", h=25)
    return a


def parallel():
    a = {}
    d = a["collective"] = Drawing(
        "两卡对向量逐元素求和。先归约到各自的一片，再将两片收集到每张卡。",
        "卡 0 和卡 1 最后各能看到哪些结果？",
        "求和 AllReduce 后两卡都得到 [4, 6]",
        181,
    )
    for x, label in [(92, "初始"), (190, "分片求和"), (303, "收集后")]:
        d.text(x, 23, label)
    for i in range(2):
        y = 38 + 56 * i
        d.text(28, y + 21, f"卡 {i}")
        d.cells(56, y, 37, [[1, 2], [3, 4]][i], "bv", h=32)
        d.arrow(133, y + 16, 160, y + 16)
        d.node(165, y, 51, [4, 6][i], "b" if not i else "v", 32)
        d.arrow(221, y + 16, 254, y + 16)
        d.choice(260, y, 85, "[4, 6]", "g", 32)
    with d.layer("after"):
        d.arrow(221, 54, 254, 103, "b", dash=True)
        d.arrow(221, 110, 254, 61, "v", dash=True)

    d = a["ddp"] = Drawing(
        "两卡分别有 2 条和 6 条等长样本。DDP 会平均两个进程的梯度。",
        "默认各占一半，如何改成各条样本等权？",
        "局部均值先乘 0.5 和 1.5，再跨卡平均",
        182,
    )
    for j, (title, cut) in enumerate([("直接平均", 0.5), ("按样本量", 0.25)]):
        y = 34 + 54 * j
        d.text(14, y + 20, title, align="start")
        with d.layer("base" if j == 0 else "after"):
            d.node(98, y, 244 * cut - 2, ["50%", "25%"][j], "b")
            d.node(98 + 244 * cut, y, 244 * (1 - cut) - 2, ["50%", "75%"][j], "v")
    d.text(137, 20, "卡 0 · 2 条", "b")
    d.text(273, 20, "卡 1 · 6 条", "v")
    with d.layer("before"):
        d.node(98, 88, 242, "各应占多少？", "n", dash=True)
    d.text(216, 137, "总样本量 2 + 6 = 8", size=13)
    d = a["fsdp"] = Drawing(
        "用一层参数的两片 A、B 为例。前向临时拼出两片，梯度归约后只保留本地部分。",
        "哪些状态长期保留，何时必须通信？",
        "参数按需聚合，梯度分片归约",
        179,
    )
    for x, t in [(84, "常驻参数"), (190, "计算本层"), (303, "归约后梯度")]:
        d.text(x, 23, t)
    for i in range(2):
        y = 39 + 55 * i
        d.text(28, y + 20, f"卡 {i}")
        d.node(57, y, 52, "AB"[i], "bv"[i])
        d.arrow(114, y + 15, 144, y + 15)
        d.cells(149, y, 43, ["A", "B"], "bv", h=30)
        d.arrow(237, y + 15, 266, y + 15)
        d.choice(271, y, 63, ["∇A", "∇B"][i], "bv"[i])
    d = a["tp"] = Drawing(
        "点积沿求和维分为两半。卡 0 对应前两项，卡 1 对应后两项。",
        "两卡算的是同一个输出位置，怎样合并？",
        "2 × 3 + 1 × 4 = 10，两个部分和应相加",
        175,
    )
    for j, (k, expression, out, c) in enumerate(
        [("卡 0", "2 × 3", "6", "b"), ("卡 1", "1 × 4", "4", "v")]
    ):
        y = 20 + 63 * j
        d.text(32, y + 20, k)
        d.node(60, y, 83, expression, c)
        d.arrow(148, y + 15, 166, y + 15)
        d.node(170, y, 44, out, c)
        d.arrow(218, y + 15, 251, 66, c)
    d.choice(254, 48, 91, "6 + 4", "g", 36, ask="拼 或 加")
    d = a["pp"] = Drawing(
        "只示意前向。三段流水线处理三个微批次，同一字母是同一个微批。",
        "沿斜线看微批 A，再看同一列谁同时工作",
        "第 3 拍三段都在工作，两端仍有空档",
        184,
    )
    for i in range(5):
        d.text(96 + 56 * i, 24, f"拍 {i + 1}", size=13)
    for j in range(3):
        y = 37 + 36 * j
        d.text(33, y + 19, f"段 {j + 1}")
        for i in range(5):
            n = i - j
            if 0 <= n < 3:
                d.node(70 + i * 56, y, 52, "ABC"[n], "bvg"[n], 28)
            else:
                d.box(70 + i * 56, y, 52, 28, "n", dash=True)
    with d.layer("after"):
        d.path("M179 32H237V142H179Z", "g", width=2)
    d = a["moe"] = Drawing(
        "固定每个专家的大小和 Top-2，把候选专家从 4 个增加到 8 个。",
        "路由器每次选两位，候选翻倍会怎样？",
        "两次都激活 2 位专家，常驻权重却变多",
        168,
    )
    for j, n in enumerate((4, 8)):
        y = 17 + j * 59
        d.text(13, y + 20, f"{n} 位", align="start")
        for i in range(n):
            x = 62 + 36 * i
            chosen = i in ([1, 3] if j == 0 else [1, 6])
            if j and chosen:
                with d.layer("before"):
                    d.node(x, y, 32, "?", "n", 30, dash=True)
                with d.layer("after"):
                    d.node(x, y, 32, f"E{i}", "g", 30, size=13, edge=True)
            else:
                d.node(x, y, 32, f"E{i}", "g" if chosen else "n", 30, size=13, edge=chosen)
    d.text(177, 125, "青色为本次选中的专家", size=13)
    d = a["ep"] = Drawing(
        "Top-1 示例。词元甲和丙送到卡 1 的 E1，乙送到卡 0 的 E0，然后按原顺序取回。",
        "跟着甲的编号看，搬运的是输入还是权重？",
        "先分发词元，专家计算后按原顺序合并",
        189,
    )
    d.text(47, 22, "词元")
    d.text(180, 22, "持有专家的卡")
    d.text(312, 22, "输出")
    for i, t in enumerate("甲乙丙"):
        y = 33 + 40 * i
        c = "b" if i == 1 else "v"
        d.node(21, y, 52, t, c, 29)
        mid = 60 if i == 1 else (104 if i == 0 else 127)
        d.arrow(76, y + 14, 113, mid, c)
        with d.layer("after"):
            d.arrow(243, mid, 282, y + 14, c)
        d.choice(286, y, 52, t + "′", c, 29)
    d.node(117, 41, 122, "卡 0 · E0", "b", 38)
    d.node(117, 93, 122, "卡 1 · E1", "v", 45)
    d = a["overlap"] = Drawing(
        "前沿精读第 3 讲。第三块在第 13 毫秒才就绪，计算单元第 8 毫秒就已空闲。",
        "看两条时间线，第三块最早几点能开算？",
        "取较晚时刻 13 ms，空等 13 − 8 = 5 ms",
        175,
    )
    origin = 66
    u = 17
    for i in (0, 2, 4, 8, 13, 16):
        d.line(origin + i * u, 23, origin + i * u, 110, "", dash=True)
        d.text(origin + i * u, 129, i, size=13)
    for j, (name, starts, widths) in enumerate(
        [("传输", [0, 2, 4], [2, 2, 9]), ("计算", [2, 5, 13], [3, 3, 3])]
    ):
        y = 28 + j * 46
        d.text(32, y + 19, name)
        for k, (start, width) in enumerate(zip(starts, widths, strict=True)):
            if j == 1 and k == 2:
                with d.layer("before"):
                    d.node(origin + 8 * u, y, 8 * u - 2, "何时开算？", "n", dash=True)
                with d.layer("after"):
                    d.node(origin + 8 * u, y, 5 * u - 2, "空等 5", "o")
                    d.node(origin + 13 * u, y, 3 * u - 2, 3, "g")
            else:
                d.node(origin + start * u, y, width * u - 2, k + 1, "bg"[j])
    d.text(31, 129, "ms", size=13)
    d = a["balance"] = Drawing(
        "DeepInfer 练习中的单副本放置。上排是卡 0 本地和卡 1 远端，下面是卡 0 目标槽位。",
        "从旧槽位连到目标槽位，谁必须跨卡？",
        "E2 本卡复制，E1 不动，只从远端取 E4",
        190,
    )
    d.text(101, 22, "卡 0 · 旧槽位", "b")
    d.text(264, 22, "卡 1 · 远端", "o")
    d.cells(22, 33, 50, ["E0", "E1", "E2"], "b", h=29)
    d.cells(190, 33, 50, ["E3", "E4", "E5"], "o", h=29)
    with d.layer("after"):
        d.arrow(145, 64, 46, 102, "b")
        d.arrow(95, 64, 95, 102, "g")
        d.arrow(263, 64, 146, 102, "o")
    with d.layer("before"):
        d.text(176, 87, "?", size=17)
    d.cells(22, 105, 50, ["E2", "E1", "E4"], "n", h=29)
    d.text(261, 125, "卡 0 · 目标")
    d = a["cp"] = Drawing(
        "八张卡，每两张合算一段上下文。专家并行可以复用相同设备。",
        "每对占 2 张卡，能并排跑几个上下文？",
        "8 ÷ 2 = 4 组，不能再乘一次专家并行度",
        169,
    )
    for j in range(4):
        x = 14 + j * 84
        d.cells(x, 24, 41, [f"卡{j * 2}", f"卡{j * 2 + 1}"], "bv", h=31, size=13)
        d.path(f"M{x + 4} 63v8h70v-8", "n")
        d.arrow(x + 39, 72, x + 39, 84)
        d.choice(x, 86, 78, "上下文 " + "ABCD"[j], "g", 31, size=13)
    return a
