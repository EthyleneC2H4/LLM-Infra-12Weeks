"""Illustrate the difference between data, supervision and a measured outcome."""

from .drawing import Drawing


def draw():
    figures = {}
    d = figures["dedup"] = Drawing(
        "示意集合中每个 ID 在同一侧只出现一次，再检查左右两侧的交集。",
        "同一侧没有重复，哪一条却见过两次？",
        "示意中 08 重复。W03 跨集重复从 32 降到 0",
        164,
    )
    for i, values in enumerate((["03", "08", "12"], ["08", "15", "26"])):
        y = 15 + i * 58
        d.text(16, y + 19, ["训练集", "验证集"][i], align="start")
        for j, v in enumerate(values):
            x = 86 + 86 * j
            if v == "08":
                with d.layer("before"):
                    d.node(x, y, 72, v, "v" if i else "b")
                with d.layer("after"):
                    d.node(x, y, 72, v, "o", edge=True)
            else:
                d.node(x, y, 72, v, "v" if i else "b")
    with d.layer("after"):
        d.arrow(208, 46, 122, 71, "o", dash=True)

    d = figures["leak"] = Drawing(
        "训练和评估之间有一个回路。哪一份数据可以把结果反馈给调参步骤？",
        "两条反馈线中，哪条应该断开？",
        "用开发集选版本，定版后才打开测试集",
        185,
    )
    d.node(13, 60, 86, "调参数", "b")
    d.arrow(102, 75, 130, 75)
    d.node(133, 60, 90, "候选模型", "v")
    for i, (t, c) in enumerate([("开发集", "g"), ("测试集", "o")]):
        y = 13 + 92 * i
        d.arrow(226, 75, 259, y + 15, c)
        d.node(263, y, 84, t, c)
        d.line(56, y + 15, 261, y + 15, c, dash=True)
        d.arrow(56, y + 15, 56, 57 if i == 0 else 93, c)
        d.choice(115, y, 82, "停" if i else "可反馈", c, 30)
    d = figures["resume"] = Drawing(
        "W03 在第 70 步分叉，到第 140 步都与连续训练的权重做差。",
        "两条恢复路径与连续训练相差多少？",
        "比较同一步的最大参数差，越接近 0 越好",
        182,
    )
    d.text(16, 22, "W03 · 从第 70 步恢复", align="start", size=14)
    d.text(294, 22, "最大参数差", size=13)
    d.node(12, 64, 76, "断点", "b", 33)
    for i, (t, out, c) in enumerate(
        [("保留优化器", "0.000", "g"), ("重置优化器", "0.145", "o")]
    ):
        y = 37 + 57 * i
        d.arrow(90, 80, 115, y + 16, c)
        d.node(118, y, 106, t, "n", 32)
        d.arrow(226, y + 16, 247, y + 16, c)
        d.choice(251, y, 90, out, c, 32)
    d = figures["eval"] = Drawing(
        "目标编码 B1。每对一项得半分，比较三条输出的格式、完全匹配和奖励。",
        "三个都能解析，能拿到一样的分数吗？",
        "格式 3/3 · 全对 1/3 · 平均奖励 0.5",
        187,
    )
    for x, t in zip((53, 138, 220, 304), ("目标 B1", "格式", "全对", "奖励"), strict=True):
        d.text(x, 23, t)
    for i, (code, reward) in enumerate([("B1", "1"), ("B0", "0.5"), ("A0", "0")]):
        y = 35 + 38 * i
        d.node(18, y, 70, code, "b", 29)
        d.node(103, y, 70, "✓", "g", 29)
        d.choice(185, y, 70, "✓" if i == 0 else "×", "g" if not i else "o", 29)
        d.choice(269, y, 70, reward, ["g", "v", "o"][i], 29)
    d = figures["control"] = Drawing(
        "同一模型起点的两次训练。横向对照种子、学习率和更新次数。",
        "找出两次运行之间唯一改变的量",
        "固定数据顺序和训练配置，只改更新步数",
        170,
    )
    for x, t in [(118, "种子"), (208, "学习率"), (303, "步数")]:
        d.text(x, 25, t)
    for i, y in enumerate((37, 86)):
        d.text(38, y + 19, ["方案甲", "方案乙"][i])
        d.node(80, y, 76, "42", "n")
        d.node(163, y, 90, "0.003", "n")
        with d.layer("before"):
            d.node(262, y, 82, [70, 140][i], "n")
        with d.layer("after"):
            d.node(262, y, 82, [70, 140][i], ["b", "g"][i], edge=True)
    return figures


def post():
    figures = {}
    d = figures["sft"] = Drawing(
        "Qwen 的工单示例，类别字母和紧急度数字组成回答。",
        "B 代表物流，1 代表紧急。该教哪一段？",
        "示范目标是 B、1 和结束符，提示只作条件",
        172,
    )
    d.node(14, 11, 332, "包裹还没到，请加急处理", "b", 33)
    d.arrow(180, 46, 180, 62)
    d.node(14, 66, 135, "工单提示", "n")
    for x, w, v in [(155, 47, "B"), (208, 47, "1"), (261, 83, "结束符")]:
        d.choice(x, 66, w, v, "g")
    d.text(82, 119, "不计入损失")
    d.text(247, 119, "监督目标", "g")

    d = figures["lora"] = Drawing(
        "同一输入分成主干和低秩支路，两条路径的输出相加。图中省略固定缩放系数。",
        "m → r → n，哪些权重会接收更新？",
        "只训练 A 和 B · 共 r × (m + n) 个参数",
        185,
    )
    d.node(12, 56, 55, "输入", "n", 32)
    d.line(67, 72, 80, 72)
    d.line(80, 31, 80, 111)
    d.arrow(80, 31, 114, 31)
    d.node(117, 15, 133, "原权重 W", "b", 32)
    d.arrow(80, 111, 101, 111)
    d.node(104, 95, 69, "A · m→r", "v", 32, size=13)
    d.arrow(176, 111, 191, 111, "v")
    d.node(194, 95, 70, "B · r→n", "v", 32, size=13)
    d.path("M250 31H282V111H265", "n")
    d.arrow(282, 72, 304, 72)
    d.dot(282, 72, "n", 3)
    d.node(307, 56, 39, "＋", "g", 32)
    d.choice(123, 55, 123, "W 冻结", "b", 28, ask="主干是否变？")
    d = figures["mask"] = Drawing(
        "以第 4 周倒序任务为例。每列将输入和它负责预测的下一枚目标对齐。",
        "等号所在列的目标是 2，要计损失吗？",
        "前 5 个标签忽略，从等号所在列开始计分",
        170,
    )
    for i, (name, values) in enumerate(
        [("输入", "^4082=2804"), ("目标", "4082=2804;"), ("计分", "×××××✓✓✓✓✓")]
    ):
        y = 12 + 41 * i
        d.text(14, y + 19, name, align="start")
        if i < 2:
            d.cells(57, y, 29, list(values), "bbbbbbbbbb" if i == 0 else "nnnnnggggg", h=29)
        else:
            with d.layer("before"):
                d.cells(57, y, 29, list("×××××?✓✓✓✓"), "nnnnnngggg", h=29)
            with d.layer("after"):
                d.cells(57, y, 29, list(values), "nnnnnggggg", h=29)
    d.arrow(215, 42, 215, 51, "g")

    d = figures["dpo"] = Drawing(
        "同一提示下比较偏好回答与另一条回答。各列给出两条回答的总对数概率，以假设数值示范。",
        "纵向做差，再对照冻结的参考策略",
        "对数概率差从 1 变成 3，相对差为 2",
        215,
    )
    for x, l in [(56, "回答"), (171, "参考策略"), (292, "当前策略")]:
        d.text(x, 22, l)
    for j, (name, a, b) in enumerate([("偏好", "−2", "−1"), ("另一条", "−3", "−4")]):
        y = 33 + j * 40
        d.node(12, y, 89, name, ["g", "n"][j], 29)
        d.node(122, y, 98, a, "n", 29)
        d.node(243, y, 98, b, "b", 29)
    d.line(15, 113, 344, 113, "")
    d.text(57, 143, "两者之差")
    d.choice(122, 123, 98, "1", "n", 29)
    d.choice(243, 123, 98, "3", "g", 29)
    d.text(180, 171, "示意 · 每条回答的总对数概率", size=13)

    d = figures["rlhf"] = Drawing(
        "经典 RLHF 先用人的偏好训练奖励模型，再用得到的评分更新生成策略。",
        "哪一步需要人比较回答？哪一步自动打分？",
        "偏好训练评分器，评分再指导策略更新",
        174,
    )
    d.chain(14, ["人比较 A、B", "偏好样本", "奖励模型"], "bvg", size=13)
    d.arrow(299, 48, 299, 83, "g")
    d.node(14, 86, 93, "更新策略", "b")
    d.choice(133, 86, 93, "奖励分数", "v", 30, ask="什么信号？")
    d.node(251, 86, 95, "评新回答", "g")
    d.arrow(248, 101, 229, 101)
    d.arrow(130, 101, 110, 101)
    d.text(107, 70, "先学会评分，再用于训练", size=13)
    d = figures["rlvr"] = Drawing(
        "W04 的倒序任务要求完整匹配，包括最后的结束符。",
        "两份回答只差结束符，奖励相同吗？",
        "少一枚结束符也不满足整串匹配",
        173,
    )
    d.node(14, 10, 332, "输入  ^4082=     ·     目标  2804;", "v")
    for j in range(2):
        y = 52 + j * 40
        d.cells(
            24,
            y,
            43,
            list("2804") + [";" if not j else "空"],
            "bbbb" + ("g" if not j else "o"),
            h=28,
        )
        d.arrow(240, y + 14, 257, y + 14)
        d.choice(261, y, 77, "1 分" if not j else "0 分", "o" if j else "g", 28)
    d = figures["tailbatch"] = Drawing(
        "RollPacker 图 3 的三个短轮分别有一题较慢。沿着被推迟的题号找到下一步。",
        "每轮先收三题，慢题去了哪里？",
        "第 3、5、12 题在长轮用新策略重采",
        181,
    )
    for j, k in enumerate([3, 5, 12]):
        y = 13 + j * 42
        d.text(13, y + 18, f"短轮 {j + 1}", align="start")
        d.cells(
            66,
            y,
            31,
            [j * 4 + i for i in range(1, 5)],
            ["o" if j * 4 + i == k else "g" for i in range(1, 5)],
            h=26,
        )
        d.arrow(193, y + 13, 222, 70, "o")
    d.choice(228, 49, 115, "3 · 5 · 12", "o", 41, ask="后续处理")
    with d.layer("after"):
        d.text(285, 113, "长轮重采", "o")

    d = figures["rollout"] = Drawing(
        "本轮策略先生成回答，再对实际采到的序列评分和更新。",
        "哪一次生成要同时保留动作的概率？",
        "用本轮策略采样，记录概率，打分后再更新",
        173,
    )
    d.node(12, 16, 94, "当前策略", "b")
    d.arrow(108, 31, 128, 31)
    d.node(130, 16, 96, "生成回答", "v")
    d.arrow(228, 31, 249, 31)
    d.node(251, 16, 96, "验证打分", "g")
    d.arrow(178, 48, 178, 86, "v")
    d.choice(124, 89, 109, "采样概率", "v", 30, ask="另存什么？")
    d.arrow(299, 47, 299, 87, "g")
    d.node(252, 89, 94, "策略更新", "g")
    d.arrow(236, 104, 249, 104, "v")
    d.node(12, 89, 94, "下一轮", "b")
    d.path("M300 120V131H59V121", "b")
    d.arrow(59, 87, 59, 49, "b")

    d = figures["grpo"] = Drawing(
        "同一问题的三条回答按奖励画条形，虚线是组内奖励均值。",
        "同组平均为 0.5，哪些回答高于均值？",
        "相对均值比较。全组同分时没有相对优势",
        180,
    )
    for j, n in enumerate((1, 0.5, 0)):
        y = 22 + 39 * j
        d.text(16, y + 14, "回答 " + "ABC"[j], align="start")
        d.box(82, y, 180, 20, "n")
        if n:
            d.box(82, y, 180 * n, 20, "b", solid=True)
        d.text(283, y + 15, n)
        d.choice(
            305, y - 3, 40, ["＋", "0", "−"][j], "g" if not j else "n" if j == 1 else "o", 26
        )
    d.line(172, 10, 172, 125, "o", dash=True, width=2)
    d.text(172, 139, "均值", "o", 12)
    d = figures["rloo"] = Drawing(
        "同一提示产生三条奖励。算第一条的优势时，基线只取另外两条。",
        "留出第一条，另外两条的均值是多少？",
        "优势 = 1 − 0.25 = 0.75",
        174,
    )
    for j, (name, val) in enumerate([("目标回答", "1"), ("另一个", "0.5"), ("另一个", "0")]):
        x = 17 + 113 * j
        d.text(x + 48, 22, name)
        d.node(x, 32, 96, val, "b" if not j else "v", 31)
    d.arrow(178, 65, 212, 92, "v")
    d.arrow(291, 65, 241, 92, "v")
    d.choice(162, 94, 131, "基线 0.25", "v", 30, ask="基线 ?")
    d.node(25, 94, 78, "1", "b", 30)
    d.text(132, 114, "−", "n", 20)
    return figures
