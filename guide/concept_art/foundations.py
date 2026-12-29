"""从一行输入追到模型，再看一次参数更新。"""

import json
import math

from .drawing import ROOT, Drawing


def draw():
    figures = {}
    d = figures["stack"] = Drawing(
        "按一条矩阵乘调用从上到下读，右侧是本次调用的例子。",
        "框架发出矩阵乘，下面还需要什么？",
        "算子在设备上执行，数据要从存储读入",
        192,
    )
    for i, (layer, example, c) in enumerate(
        [
            ("框架", "PyTorch 发起 XW", "b"),
            ("算子", "矩阵乘内核", "v"),
            ("存储", "读 X 和 W，写入结果", "o"),
            ("设备", "CPU 或 GPU", "g"),
        ]
    ):
        y = 9 + 38 * i
        d.node(18, y, 102, layer, c, 27)
        if i:
            d.arrow(69, y - 10, 69, y - 2)
        if i in (1, 2):
            d.choice(
                138,
                y,
                202,
                example,
                c,
                27,
                ask="执行哪项运算？" if i == 1 else "读写哪些数据？",
            )
        else:
            d.text(150, y + 18, example, c, align="start")

    d = figures["tokens"] = Drawing(
        "Qwen2.5 的分词示例。圆点 · 代表一个空格，两行只差一个空格。",
        "· 代表空格，观察哪一段单独成了词元",
        "本例从 2 枚变成 3 枚，多出 ID 220",
        174,
    )
    probes = json.loads((ROOT / "examples/w01/qwen-spaces.json").read_text())["sample"]
    for j, entry in enumerate(probes):
        prompt = entry["text"].replace(" ", "·")
        ids = entry["raw_token_ids"]
        y = 12 + 65 * j
        d.text(16, y + 13, prompt, "n", 15, align="start")
        d.text(344, y + 13, "Qwen2.5 · ID", size=12, align="end")
        d.node(16, y + 22, 108, ids[0], "b", 28)
        if j:
            d.choice(131, y + 22, 77, ids[1], "o", 28)
        d.node(215 if j else 131, y + 22, 108, ids[-1], "g", 28)
    # These token IDs are from the course tokenizer with special tokens disabled.

    example = json.loads((ROOT / "examples/w01/w01-base.json").read_text())["result"]
    d = figures["next"] = Drawing(
        "把 11 枚字符排成一行，下面两行分别去掉末位和首位。",
        "沿等号这一列向下看，下一枚是什么？",
        "对齐成 10 对，等号所在行预测第一位 4",
        167,
    )
    for j, (name, seq) in enumerate(
        [("原文", example["record"]), ("输入", example["x"]), ("目标", example["y"])]
    ):
        y = [10, 53, 95][j]
        d.text(13, y + 18, name, align="start")
        d.cells(
            52,
            y,
            27,
            [None if j == 2 and i == 5 else v for i, v in enumerate(seq)],
            ["v" if t == "=" else "n" if j == 0 else "b" if j == 1 else "g" for t in seq],
        )
    d.choice(187, 95, 24, "4", "g", 26)
    with d.layer("after"):
        d.arrow(199, 80, 199, 93, "g")

    d = figures["shape"] = Drawing(
        "蓝色平面表示样本，纵向是位置，横向是每个位置的词表候选。",
        "先数样本，再数行和每行的候选",
        "logits 形状为 [2, 10, 13]",
        184,
    )
    for i, c in [(1, "v"), (0, "b")]:
        x = 72 + 17 * i
        y = 32 - 16 * i
        d.box(x, y, 143, 100, c, edge=True)
        for j in range(1, 13):
            d.line(x + j * 11, y, x + j * 11, y + 100, c, width=0.7)
        for j in range(1, 10):
            d.line(x, y + j * 10, x + 143, y + j * 10, c, width=0.7)
    d.text(34, 85, "10 行", "b")
    d.text(292, 29, "2 条样本", "v")
    d.text(289, 121, "13 个候选", "b")
    d.line(224, 115, 238, 115, "b")
    with d.layer("before"):
        d.node(253, 58, 83, "B × T × ?", "n", 32, size=13, dash=True)
    with d.layer("after"):
        d.box(72, 122, 143, 10, "g", solid=True, r=1)
        d.node(241, 58, 107, "2 × 10 × 13", "g", 32)

    d = figures["logits"] = Drawing(
        "三个输入位置各产生一行词表分数。示例只显示三个候选，采用贪心解码。",
        "输入末尾没有填充。先找行，再找最大值",
        "读最后一行，最大分数 2.1 对应词元 4",
        184,
    )
    d.text(46, 23, "输入")
    for j, name in enumerate(["4", "0", "8"]):
        d.text(121 + 62 * j, 23, "词 " + name)
    for i, (word, vals) in enumerate(
        [("8", [0.6, 1.6, -0.1]), ("2", [0.3, 1.4, 0.8]), ("=", [2.1, 0.7, -0.2])]
    ):
        y = 33 + 36 * i
        d.node(19, y, 52, word, "b", 27)
        d.cells(92, y, 62, vals if i != 2 else [None, *vals[1:]], "n", h=27, gap=4)
    with d.layer("after"):
        d.arrow(280, 118, 302, 118)
    with d.layer("before"):
        d.node(308, 69, 36, "?", "n", 27, dash=True)
    with d.layer("after"):
        d.node(308, 105, 36, "4", "g", 27, edge=True)
    with d.layer("before"):
        d.node(92, 105, 58, "2.1", "n", 27)
    with d.layer("after"):
        d.node(92, 105, 58, "2.1", "g", 27, edge=True)

    d = figures["attention"] = Drawing(
        "单头示例。查询先匹配三个键，得到的权重再作用于三个值。",
        "每条路径上的权重最后要乘什么？",
        "先归一化，再按 0.2、0.5、0.3 混合 V",
        178,
    )
    d.node(12, 53, 49, "Q", "b", 31)
    for j, wt in enumerate(["0.2", "0.5", "0.3"]):
        y = 11 + j * 46
        d.line(61, 68, 89, y + 14, "b", width=1.6)
        d.node(89, y, 42, "K" + str(j + 1), "b", 28)
        d.arrow(134, y + 14, 150, y + 14)
        d.node(154, y, 46, wt, "v", 28)
        d.text(212, y + 19, "×")
        d.choice(224, y, 42, "V" + str(j + 1), "g", 28)
        d.line(266, y + 14, 296, 69, "g", width=float(wt) * 6)
    d.node(295, 54, 52, "求和", "g", 30)
    d = figures["causal"] = Drawing(
        "方阵行是查询位置，列是被查看的位置。第四列的输入被改动。",
        "若改写第 4 列，第 2 行能看到它吗？",
        "第 2 行只看前两列，预测不受影响",
        198,
    )
    for i in range(4):
        d.text(71 + i * 30, 25, str(i + 1), "o" if i == 3 else "n")
        d.text(34, 54 + i * 30, str(i + 1), "v" if i == 1 else "n")
        for j in range(4):
            x = 58 + j * 30
            y = 35 + i * 30
            if i == 1:
                d.choice(x, y, 26, "✓" if j <= i else "×", "g" if j <= i else "n", 26)
            else:
                d.node(x, y, 26, "✓" if j <= i else "×", "g" if j <= i else "n", 26)
    d.text(253, 40, "列 = 输入位置")
    d.text(255, 68, "行 = 查询位置")
    d.node(191, 85, 128, "✓ 可见   × 遮住", "n", 27, size=13)
    d.text(257, 137, "改写第 4 列", "o")

    d = figures["transformer"] = Drawing(
        "三个位置用三条水平线表示。注意力可跨位置，前馈网络在每个位置内处理特征。",
        "哪一段连接了不同位置？",
        "注意力跨位置，前馈层逐位置变换",
        183,
    )
    for j, t in enumerate(["位置", "注意力", "前馈层", "输出"]):
        d.text([36, 130, 228, 322][j], 22, t)
    for i, t in enumerate(("甲", "乙", "丙")):
        y = 32 + 37 * i
        d.node(16, y, 40, t, "n", 27)
        d.arrow(57, y + 13, 99, y + 13, "b")
        d.node(103, y, 53, f"A{i + 1}", "b", 27)
        d.arrow(159, y + 13, 197, y + 13)
        d.node(201, y, 54, "FFN", "v", 27)
        d.arrow(259, y + 13, 297, y + 13, "v")
        d.node(301, y, 42, t + "′", "g", 27)
    with d.layer("after"):
        for i, j in [(0, 1), (0, 2), (1, 2)]:
            d.arrow(58, 45 + i * 37, 101, 45 + j * 37, "b")
    with d.layer("before"):
        d.node(67, 66, 26, "?", "n", 28, dash=True)
    return figures


def training():
    figures = {}
    d = figures["ce"] = Drawing(
        "横轴是正确词的预测概率，纵轴是负对数损失。",
        "把概率从 0.1 移到 0.5，读纵轴",
        "单位置损失从 2.30 降到 0.69",
        182,
    )
    d.text(54, 18, "损失")
    d.line(44, 25, 44, 120)
    d.arrow(44, 120, 337, 120)
    d.text(242, 139, "正确词概率")

    def pos(probability):
        return (44 + 276 * probability, 120 + 37 * math.log(probability))

    d.path(
        "M" + "L".join(f"{a:.2f} {b:.2f}" for a, b in (pos(i / 100) for i in range(8, 101))),
        "b",
        width=2.5,
    )
    for x, c in [(0.1, "o"), (0.5, "g")]:
        u, v = pos(x)
        d.line(u, v, u, 120, c, dash=True)
        d.dot(u, v, c)
        d.text(u, 139, x, c)
        d.choice(u + 12, v - 27, 53, f"{-math.log(x):.2f}", c, 24)
    d.text(324, 43, "L = −ln p", "b", 16, align="end")

    d = figures["autograd"] = Drawing(
        "同一个标量参数 w 被两条分支使用，反传时收到两个带符号的贡献。",
        "沿箭头向左走，合并两条路径",
        "同一参数收到 +3 和 −1，梯度为 +2",
        158,
    )
    d.node(256, 42, 89, "同一损失", "n", 34)
    for i, (label, c) in enumerate([("路径一 · +3", "g"), ("路径二 · −1", "o")]):
        y = 12 + 63 * i
        d.node(115, y, 110, label, c, 32)
        d.arrow(255, 57, 229, y + 16, c)
        d.arrow(112, y + 16, 87, 57, c)
    d.choice(12, 41, 72, "梯度 +2", "g", 34, ask="梯度 ?")

    d = figures["optim"] = Drawing(
        "同一批数据和同一权重起点，两条恢复路径是否拥有相同的优化器状态？",
        "只拿走权重，优化器还缺哪几项？",
        "AdamW 更新还要用步数和两个矩估计",
        179,
    )
    d.text(180, 22, "断点里与这次更新有关的量")
    for x, t, c in [
        (13, "权重 W", "b"),
        (99, "步数 t", "n"),
        (185, "一阶矩 m", "v"),
        (271, "二阶矩 v", "v"),
    ]:
        d.node(x, 38, 76, t, c, 30, size=13)
        d.line(x + 38, 70, x + 38, 85, c)
    d.line(51, 85, 309, 85)
    d.arrow(180, 85, 180, 101)
    d.choice(94, 104, 172, "下一步 AdamW 更新", "g", 28, ask="下一步能否对齐？")

    d = figures["lr"] = Drawing(
        "W02 实验。固定批次和初始参数，比较 60 次更新前后的训练交叉熵。",
        "两组首步梯度范数都约为 1.38",
        "学习率为 0，非零梯度也不会改变参数",
        180,
    )
    for x, t in [(70, "学习率"), (181, "更新前"), (299, "60 步后")]:
        d.text(x, 23, t)
    for j, tag in enumerate(["base", "freeze"]):
        r = json.loads((ROOT / f"examples/w02/w02-{tag}.json").read_text())["result"]
        y = 36 + 46 * j
        d.node(18, y, 103, f"{r['lr']:g}", "b" if j == 0 else "o", 32)
        d.text(181, y + 21, f"{r['before']['all_ce']:.3f}")
        d.arrow(218, y + 16, 248, y + 16)
        d.choice(255, y, 88, f"{r['train']['all_ce']:.3f}", "g" if not j else "o", 32)
    d.text(180, 135, "W02 · 同一小批数据的交叉熵", size=12)

    d = figures["fit"] = Drawing(
        "第 2 周第 60 步后，同一个模型分别在训练批次和留出批次上做完整序列匹配。",
        "同一模型，换一批样本再试",
        "训练批次全对，留出批次仍可能全错",
        177,
    )
    d.node(84, 9, 192, "同一模型 · W02 第 60 步", "v", 30)
    for i, (name, inp, guess, c) in enumerate(
        [("训练批次", "3771", "3771", "g"), ("留出批次", "7947", "7261", "o")]
    ):
        x = 15 + i * 180
        d.arrow(180, 40, x + 75, 56)
        d.text(x + 75, 76, f"{name} · {inp}")
        d.choice(
            x,
            87,
            150,
            guess + ("  ✓" if not i else "  ×"),
            c,
            35,
            ask="模型会输出什么？",
            size=14,
        )

    d = figures["accum"] = Drawing(
        "两张数据并行卡，每卡每个小批次 4 条样本。横向八格表示累积八次。",
        "每格代表 4 条，合并两卡再更新一次",
        "4 条 × 8 次 × 2 卡 = 64 条 / 更新",
    )
    for j in range(2):
        y = 14 + j * 39
        d.text(15, y + 19, f"卡 {j}", align="start")
        d.cells(55, y, 31, ["4"] * 8, "b" if not j else "v")
        d.line(304, y + 13, 322, y + 13)
    d.line(322, 27, 322, 102)
    d.arrow(322, 102, 286, 102)
    d.choice(71, 88, 210, "合并梯度 · 更新一次", "g", 26, ask="这一步累计多少样本？")

    d = figures["gradclip"] = Drawing(
        "范数上限为 1，比较裁剪前的两个梯度范数和阈值。",
        "虚线是阈值 1.0。哪条会被缩短？",
        "0.6 不变，1.6 按比例缩至约 1.0",
        165,
    )
    d.line(219, 23, 219, 118, "o", dash=True)
    d.text(219, 17, "阈值 1.0", "o", 13)
    for j, (norm, c) in enumerate([(0.6, "b"), (1.6, "v")]):
        y = 37 + 50 * j
        d.text(35, y + 15, norm)
        d.box(64, y, 155 * norm, 18, c)
        d.line(64, y + 9, 64 + 155 * norm, y + 9, c, width=3)
        with d.layer("after"):
            d.line(64, y + 23, 64 + 155 * min(norm, 1), y + 23, "g", width=4)
            d.text(64 + 155 * min(norm, 1) + 23, y + 28, f"{min(norm, 1):.1f}", "g", 13)

    d = figures["weighting"] = Drawing(
        "每一格是一枚有效目标。蓝组两枚均值 1，紫组六枚均值 3。",
        "每格等权。先恢复两组各自的总损失",
        "(2 × 1 + 6 × 3) ÷ 8 = 2.5",
    )
    d.text(56, 25, "2 枚", "b")
    d.text(219, 25, "6 枚", "v")
    d.cells(16, 37, 41, [1, 1, 3, 3, 3, 3, 3, 3], "bbvvvvvv", h=32)
    d.arrow(56, 70, 127, 86, "b")
    d.arrow(219, 70, 201, 86, "v")
    d.choice(83, 87, 194, "20 ÷ 8 = 2.5", "g", 27, ask="除以 2 还是除以 8？")

    d = figures["pretrain"] = Drawing(
        "每格表示一枚教学词元。依次给模型更长的前缀，在原文里寻找监督信号。",
        "不需要逐句标注，接在前缀后面的是谁？",
        "把文本右边相邻的词元当作目标",
        180,
    )
    d.text(17, 25, "原文", align="start")
    d.cells(77, 7, 62, ["春", "风", "又", "来"], "b")
    for j in range(3):
        y = 41 + j * 33
        d.text(17, y + 18, f"步 {j + 1}", align="start", size=13)
        d.cells(77, y, 62, list("春风又"[: j + 1]), "n")
        d.choice(77 + (j + 1) * 62, y, 59, "风又来"[j], "g", 26)

    lm = json.loads((ROOT / "examples/qwen/lm.json").read_text())
    d = figures["cpt"] = Drawing(
        "Qwen 工单开发集样例。比较无标签继续训练前后的正文损失和受限分流命中数。",
        "同一开发集，分别观察语言和分流表现",
        "语言损失降低，分流仍然只对 3 / 16",
        181,
    )
    d.text(182, 23, "原模型")
    d.text(296, 23, "继续训练后")
    for j, (t, a, b) in enumerate(
        [
            ("正文平均 NLL", f"{lm['dev_nll_before']:.3f}", f"{lm['dev_nll_after']:.3f}"),
            ("分流全对", "3 / 16", f"{lm['metrics']['route_exact']} / {lm['metrics']['n']}"),
        ]
    ):
        y = 35 + 43 * j
        d.text(15, y + 21, t, align="start")
        d.node(135, y, 90, a, "b")
        d.arrow(227, y + 15, 244, y + 15)
        d.choice(247, y, 96, b, "g" if j == 0 else "o")
    d.text(180, 134, "NLL 为负对数似然，越低越好", size=12)
    return figures
