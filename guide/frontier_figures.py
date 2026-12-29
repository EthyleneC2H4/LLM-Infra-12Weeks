"""课程示意图。GitHub 展示原理和第二组，交互版按随附记录逐组画图。"""

from fractions import Fraction
from html import escape

WIDTH, HEIGHT = 356, 188
INK, MUTED, LINE = "#16312d", "#4c665f", "#c9ddd6"
GREEN, BLUE, AMBER, PURPLE = "#076557", "#355886", "#99431a", "#654488"
FILLS = {
    GREEN: "#d5eee4",
    BLUE: "#e0ebf9",
    AMBER: "#ffe8d2",
    PURPLE: "#eee6f7",
    MUTED: "#e3ebe9",
}


class Panel:
    """固定坐标系，图中的数字、标签和英文缩写都保留为文本。"""

    def __init__(self, title):
        self.title = title
        self.items = [f"<title>{escape(title)}</title>"]
        self.rect(0, 0, WIDTH, HEIGHT, "#f4f7f6", 12)

    def rect(self, x, y, w, h, color, radius=5):
        self.items.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius}" fill="{color}"/>'
        )

    def text(self, x, y, label, color=INK, size=14, align="middle", weight=560):
        self.items.append(
            f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{align}">{escape(str(label))}</text>'
        )

    def label(self, x, y, w, label, color=GREEN, h=32):
        self.rect(x, y, w, h, FILLS[color])
        self.text(x + w / 2, y + h / 2 + 5, label, color)

    def rule(self, x, y, right, bottom, color=LINE, *, dotted=False):
        dash = ' stroke-dasharray="3 3"' if dotted else ""
        self.items.append(
            f'<path d="M{x:g} {y:g}L{right:g} {bottom:g}" stroke="{color}" '
            f'stroke-width="1.6" fill="none"{dash}/>'
        )

    def head(self, label):
        self.text(16, 26, label, size=16, align="start", weight=650)

    def foot(self, label, color=GREEN):
        self.rule(16, 151, 340, 151)
        self.text(178, 174, label, color)

    def svg(self, x=0):
        items = "\n    ".join(self.items)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" x="{x}" width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
            'font-family="Inter, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">\n'
            f"    {items}\n  </svg>"
        )


def mechanism(key):
    """图解只抽取本讲要追的一段依赖。箭头与颜色之外也有文字说明。"""
    if key == "fa4":
        p = Panel("Q 和 K 产生分数，按基准算权重 P。P 乘 V 的贡献与缩放后的旧值相加。")
        p.head("跟着一个查询块看新旧两路")
        for x, name, detail in [
            (16, "Q × Kᵀ", "分数 S"),
            (136, "指数换算", "权重 P"),
            (256, "P × V", "新贡献"),
        ]:
            p.label(x, 43, 84, name, BLUE)
            p.text(x + 42, 96, detail, MUTED)
        for x in (118, 238):
            p.text(x, 65, "→", MUTED, 18)
        p.label(16, 108, 137, "旧值 × 缩放倍数", PURPLE)
        p.text(170, 129, "+", MUTED, 18)
        p.label(185, 108, 155, "当前块的新贡献")
        p.foot("先对齐基准再相加，最后统一归一化")
    elif key == "fsdp":
        p = Panel(
            "张量 B 有 12 格。块长为 4 时分成三块，块长为 6 时分成两块。卡间切口需落在两块之间。"
        )
        p.head("把 B 分成必须一起更新的块")
        for y, length in [(40, 4), (98, 6)]:
            p.text(14, y + 20, f"块长 {length}", MUTED, 14, "start")
            for i in range(12 // length):
                p.label(
                    73 + i * length * 22,
                    y,
                    length * 22 - 3,
                    f"B{i + 1}",
                    GREEN if i % 2 == 0 else BLUE,
                )
            for i in range(13):
                p.rule(73 + i * 22, y + 35, 73 + i * 22, y + 40, MUTED)
        p.foot("总共 12 格，允许切开的地方却不同")
    elif key == "moe":
        p = Panel(
            "两张卡送来不同的 token。A、D 与 F、H 分成两个子任务，同一个专家可以逐块计算。"
        )
        p.head("同一位专家，分成两个子任务")
        for i, pair in enumerate(("A、D", "F、H")):
            y = 44 + i * 54
            p.label(14, y, 99, f"卡 {i} · {pair}", BLUE)
            p.text(129, y + 22, "→", MUTED, 18)
            p.label(144, y, 91, f"子任务 {i}", GREEN)
            p.text(250, y + 22, "→", MUTED, 18)
        p.rect(266, 44, 76, 86, FILLS[PURPLE])
        p.text(304, 84, "专家 0", PURPLE)
        p.text(304, 105, "矩阵乘", PURPLE, 13)
        p.foot("等齐当前块的来源，其他块可以继续传")
    elif key == "roll":
        p = Panel("短轮每次开四题收三题。第 3、5、12 题被推迟到第四轮，重新生成回答。")
        p.head("图 3 的题号 · 每短轮开四题收三题")
        for i, slow in enumerate((3, 5, 12)):
            y = 39 + 36 * i
            p.text(16, y + 19, f"短轮 {i + 1}", MUTED, 13, "start")
            for j in range(4):
                num = 4 * i + j + 1
                p.label(72 + 36 * j, y, 32, num, AMBER if num == slow else GREEN, 27)
            p.text(230, y + 19, "→", MUTED, 17)
            p.label(247, y, 92, f"推迟第 {slow} 题", AMBER, 27)
        p.foot("长轮重新采样第 3、5、12 题")
    elif key == "rag":
        p = Panel(
            "C1 的文档依次为 A、B、C。C6 从 B、A、D 调整成 A、B、D，原始排名附在共享前缀之后。"
        )
        p.head("图 5 的 C6 · 排名与输入次序分开")
        for y, name, docs in [
            (40, "历史 C1", "ABC"),
            (77, "检索 C6", "BAD"),
            (114, "重排 C6", "ABD"),
        ]:
            p.text(17, y + 19, name, MUTED, 14, "start")
            for i, doc in enumerate(docs):
                num = "ABCD".index(doc) + 1
                p.label(
                    100 + 80 * i,
                    y,
                    73,
                    f"{num} · {doc}",
                    GREEN if y != 77 and i < 2 else BLUE,
                    27,
                )
        p.foot("仍用 B → A → D 说明原排名")
    elif key == "pd":
        p = Panel("预填充池 P 读提示，KV 传输连接两池，解码池 D 逐步生成 token。")
        p.head("一个请求，要经过三段")
        for x, name, detail, color in [
            (14, "预填充 P", "读提示", BLUE),
            (133, "传送 KV", "传键和值", PURPLE),
            (252, "解码 D", "逐步生成", GREEN),
        ]:
            p.label(x, 53, 90, name, color, 39)
            p.text(x + 45, 121, detail, color)
        for x in (118, 237):
            p.text(x, 79, "→", MUTED, 18)
        p.foot("把各段能力换成同一单位 · 请求数 / 秒")
    else:
        raise ValueError(key)
    return p


def attention(row):
    score, threshold = row["score"], row["threshold"]
    anchor = row["anchor"]
    scale = Fraction(row["old_scale"])
    p = Panel(f"新分数 {score}，阈值 {threshold}，使用基准 {anchor}，旧量乘 {scale}。")
    p.head(f"差值 {score} − 2 = {score - 2}　·　阈值 {threshold}")
    for i, (name, val) in enumerate(
        [("旧分母", Fraction(3, 2)), ("缩放倍数", scale), ("新权重", Fraction(row["weight"]))]
    ):
        x = 14 + 120 * i
        p.text(x + 44, 57, name, MUTED)
        p.label(x, 67, 88, str(val), PURPLE if i == 1 else GREEN, 37)
    p.text(118, 91, "×", MUTED, 18)
    p.text(238, 91, "+", MUTED, 18)
    p.text(178, 134, f"新分母 = {Fraction(row['denominator'])}")
    p.foot(f"新权重 ÷ 新分母 = {row['probability']:.4f}")
    return p


def partition(row):
    a, b = row["b_parts"]
    block = row["block"]
    p = Panel(
        f"顺序 {row['order']}，块长 {block}。B 分成 {a} 和 {b} 格，"
        + ("没有切断块。" if row["aligned"] else "切口穿过块。")
    )
    p.head(f"顺序 {row['order']}　·　B 每 {block} 格一块")
    p.text(98, 59, "卡 0 · 10 格", MUTED)
    p.text(258, 59, "卡 1 · 10 格", MUTED)
    x = 18
    cut = x + 16 * row["edge"]
    for name in row["order"]:
        for i in range(12 // block if name == "B" else 1):
            w = 16 * {"A": 6, "B": block, "C": 2}[name]
            color = {"A": BLUE, "B": GREEN, "C": PURPLE}[name]
            split = x < cut < x + w
            if split:
                color = AMBER
            p.rect(x + 1, 74, w - 2, 42, FILLS[color])
            mid = x + w / 2
            if split:
                mid = (cut + x + w) / 2 if cut <= mid else (x + cut) / 2
            p.text(mid, 100, name + (str(i + 1) if name == "B" else ""), color)
            x += w
    for i in range(21):
        p.rule(18 + i * 16, 120, 18 + i * 16, 126, MUTED)
    color = GREEN if row["aligned"] else AMBER
    p.rule(cut, 47, cut, 139, color, dotted=True)
    p.foot(
        f"左卡存 {a} 格，右卡存 {b} 格 · " + ("整块保留" if row["aligned"] else "B1 被切开"),
        color,
    )
    return p


def timeline(row):
    end = row["finish"]
    wait = row["idle_ms"]
    p = Panel(
        f"三块就绪于 {row['arrivals']} 毫秒，开算于 {row['starts']} 毫秒，块间等待 {wait} 毫秒，{end} 毫秒完成。"
    )
    p.head(("边传边算" if row["stream"] else "传完再算") + f"　·　共 {end} ms")

    # Keep a common time axis across the three cases, including the slower link.
    def pos(ms):
        return 56 + 12.5 * ms

    for t in [0, 4, 8, 12, 16, 22]:
        p.rule(pos(t), 35, pos(t), 118, LINE, dotted=True)
        p.text(pos(t), 137, t, MUTED, 13)
    p.text(29, 64, "传输", MUTED)
    p.text(29, 105, "计算", MUTED)
    for i, (ready, duration, start) in enumerate(
        zip(row["arrivals"], row["transfer_ms"], row["starts"], strict=True)
    ):
        p.label(pos(ready - duration) + 1, 44, duration * 12.5 - 2, i + 1, BLUE, 29)
        if i:
            prev = row["starts"][i - 1] + 3
            if start > prev:
                p.label(
                    pos(prev) + 1,
                    85,
                    (start - prev) * 12.5 - 2,
                    f"等 {start - prev}",
                    AMBER,
                    29,
                )
        p.label(pos(start) + 1, 85, 3 * 12.5 - 2, i + 1, GREEN, 29)
    p.foot(f"块间空等 {wait} ms　·　同条件串行 {row['serial_ms']} ms")
    return p


def batches(row):
    times = row["barriers"]
    total = row["total"]
    p = Panel(f"四轮等待分别是 {times}，额外开销 {row['overhead']}，总计 {total}。")
    p.head("每轮保留的题号　·　右侧是等待时长")
    for i, (ids, barrier) in enumerate(zip(row["accepted"], times, strict=True)):
        y = 38 + i * 27
        slow = i == 3 and bool(row["restarted"])
        p.text(16, y + 15, "长轮" if slow else f"轮 {i + 1}", MUTED, 13, "start")
        p.text(60, y + 15, " · ".join(map(str, ids)), INK, 14, "start")
        p.rect(158, y, 151, 21, FILLS[MUTED])
        p.rect(158, y, barrier * 12.5, 21, FILLS[AMBER if barrier >= 10 else GREEN])
        p.rule(
            158 + barrier * 12.5,
            y + 2,
            158 + barrier * 12.5,
            y + 19,
            AMBER if barrier >= 10 else GREEN,
        )
        p.text(328, y + 16, barrier, INK, 14)
    p.foot(
        f"等待 {sum(times)} + 额外开销 {row['overhead']} = {total}",
        AMBER if row["overhead"] else GREEN,
    )
    return p


def prefix(row):
    hit, hint = row["hit"], row["hint"]
    p = Panel(
        f"本次输入顺序 {row['order']}，命中 {hit} 枚文档 token，排名说明 {hint} 枚，待算 {row['uncached']} 枚。"
    )
    p.head("从开头连续匹配　·　" + ("提示相同" if row["same_header"] else "提示已换"))
    for i, order in enumerate(["ABC", row["order"]]):
        y = 42 + i * 62
        p.text(31, y + 20, ["历史", "本次"][i], MUTED)
        header = "原提示" if i == 0 or row["same_header"] else "新提示"
        p.label(55, y, 83, header, BLUE if row["same_header"] else AMBER)
        for j, d in enumerate(order):
            x = 146 + j * 66
            shared = j < len(row["prefix"])
            p.label(x, y, 60, d, GREEN if shared else MUTED)
            if shared and not i:
                p.rule(x + 30, 76, x + 30, 102, GREEN, dotted=True)
    p.foot(f"{hit:,} 枚命中　·　排名说明另加 {hint} 枚")
    return p


def pools(row):
    rate = row["rate"]
    p = Panel(
        f"{row['prefill_cards']} 张预填充卡，{row['decode_cards']} 张解码卡。链路上限 {row['link']} 条/秒，整体上限 {rate} 条/秒。"
    )
    p.head(f"{row['prefill_cards']} 张 P + {row['decode_cards']} 张 D　·　单位为条/秒")
    names = []
    for i, (name, field) in enumerate(
        [("预填充", "prefill"), ("KV 传输", "link"), ("解码", "decode")]
    ):
        y = 40 + 36 * i
        value = row[field]
        bind = value == rate
        if bind:
            names.append(name)
        p.text(16, y + 18, name, MUTED, 14, "start")
        p.rect(84, y, 212, 24, FILLS[MUTED])
        p.rect(84, y, 212 * value / 24, 24, FILLS[AMBER if bind else BLUE])
        x = 84 + 212 * value / 24
        p.rule(x, y + 2, x, y + 22, AMBER if bind else BLUE)
        p.text(322, y + 18, value, AMBER if bind else BLUE, 15)
    p.foot("、".join(names) + f" 先到上限 · 每秒 {rate} 条", AMBER)
    return p


DRAW = {
    "fa4": attention,
    "fsdp": partition,
    "moe": timeline,
    "roll": batches,
    "rag": prefix,
    "pd": pools,
}


def spread(key, samples):
    """The static reading pairs the mechanism with the second case from the same data."""
    concept = mechanism(key)
    example = DRAW[key](samples[1])
    width = WIDTH * 2 + 12
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {HEIGHT}" '
        f'width="{width}" height="{HEIGHT}" role="img">\n'
        f"  <title>{escape(concept.title)} 第二组算例。{escape(example.title)}</title>\n"
        f"  {concept.svg()}\n  {example.svg(WIDTH + 12)}\n</svg>\n"
    )
