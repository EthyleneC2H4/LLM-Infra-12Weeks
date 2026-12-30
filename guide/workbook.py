"""Build each annotated figure and its standalone Jupyter notebook from one example."""

import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import mini_examples as mini

ROOT = Path(__file__).resolve().parents[1]
BOOK = "https://zh.d2l.ai/"
SITE = "https://ethylenec2h4.github.io/token-to-cluster/"
COMPUTE = "chapter_computational-performance/"
KV = "chapter_transformers/kv-cache.html"


@dataclass(frozen=True)
class Reading:
    title: str
    tags: tuple[str, ...]
    ask: str
    choice: str
    cases: tuple
    calculate: Callable
    lesson: str
    chapter: str
    section: str
    look_for: str
    source: str
    marker: str
    try_it: str
    check: str

    @property
    def link(self):
        return BOOK + quote(self.chapter, safe="/#-")

    @property
    def param(self):
        return next(iter(inspect.signature(self.calculate).parameters))


# Match the recording and its start time, even if the instructor reorders the playlist.
CLIPS = {
    "01": "kCc8FmEb1nY_472s",
    "02": "ChnCy9At32s_864s",
    "03": "l8pRSuU81PU_11421s",
    "04": "2oH6PWPrYFo",
    "05": "kuYAsz7zspQ",
    "06": "lw8dYsg-a7E_756s",
    "07": "l8pRSuU81PU_10012s",
    "08": "cKSwj_qZ8Jg",
    "09": "fDQaadKysSA",
    "10": "Qg_3N8pdK9s",
    "11": "jmzIvQZCLZM",
    "12": "TFCx-CixBAM",
}


READINGS = {
    "01": Reading(
        "输入和标签如何错开一格",
        ("next", "tokens"),
        "另取一条样本「^0317=0317;」。从 0 开始数，先猜等号所在的第 5 号位置要预测什么。",
        "查看位置",
        (("位置 3", 3), ("等号", 5), ("末位", 9)),
        mini.shift,
        "上下两行取自同一段文本。输入去掉末尾，目标去掉开头，所以每一列都在预测原文的下一个字符。开头的 0 也要保留。",
        "chapter_transformers/gpt.html#sec-gpt-objective",
        "11.2.2.1 自回归目标",
        "对照公式里的 t 和 t+1，找到位移发生在哪个切片。这里只用单字符词表。",
        "tiny",
        "x, y = data[:, :-1]",
        "把位置换成 4。用一句话解释，为什么这里的目标是等号，而等号位置的目标是答案首位？",
        "位置 4 的输入是 7，目标是 =。输入串保留原文第 0 到 9 号位置，标签串取原文第 1 到 10 号位置，所以再往右一格，= 对应的目标就是 0。",
    ),
    "02": Reading(
        "三次反传，梯度会留下多少",
        ("autograd", "accum"),
        "固定参数 w = 2。三次独立计算的梯度依次为 1、2、1。如果每次反传前都清零，最后会看到几？",
        "反传前",
        (("每次清零", True), ("一直累加", False)),
        mini.accumulate,
        "每次反向传播把新梯度加到原来的值上。清零决定保留多少历史贡献，学习率决定更新步长。这里固定参数，单独观察累加。",
        "chapter_preliminaries/autograd.html#重复反向传播",
        "1.5.1.3 重复反向传播",
        "选 PyTorch，观察第二次 backward 前后的 .grad。再回到训练循环找清零那一行。",
        "training",
        "opt.zero_grad(set_to_none=True)",
        "把最后一个目标 y 从 1 改成 3。先猜累加的梯度会上升还是下降，再重跑。",
        "末次梯度是 2 − 3 = −1。一直累加时，记录变成 [1, 3, 2]，第三次的负贡献把梯度从 3 拉回 2。每次清零时最后只剩 −1。",
    ),
    "03": Reading(
        "同一权重，两条恢复路径",
        ("resume", "optim"),
        "两次都从权重 1.0 出发，后两步梯度都为 1。保留上次的动量 2，和把它清零，下一步会一样吗？",
        "恢复方式",
        (("保留动量", 2.0), ("重置动量", 0.0)),
        mini.resume,
        "动量先乘 0.9，再加本次梯度。下一步会用到中断前的历史。这里用动量 SGD 演示原因，主实验用 AdamW，还需恢复取样状态和步数。",
        "chapter_builders-guide/saving-loading.html#训练检查点",
        "5.6.3 训练检查点",
        "查一份训练检查点比推理权重多保存了什么，重点看优化器的状态。",
        "training",
        'opt.load_state_dict(ck["opt"])',
        "把动量系数 0.9 改成 0。再跑两种恢复方式，哪一步开始重合？",
        "从第一次更新就重合。旧动量乘 0 后不再起作用，两条路径的权重都依次为 1、0.9、0.8。",
    ),
    "04": Reading(
        "从哪一列开始给回答打分",
        ("mask", "sft"),
        "提示是「^4082=」，答案是倒序的「2804;」。只想给答案计损失，错位后的标签应该跳过几列？",
        "忽略标签",
        (("0 列", 0), ("5 列", 5), ("6 列", 6)),
        mini.supervise,
        "点号代表被忽略的目标。输入有 6 枚提示词元，等号这一列已经预测第一枚答案，所以跳过 5 列。提示仍是模型可见的上下文。",
        "chapter_deep-reinforcement-learning/rl-sequences.html#将回答视作一条轨迹",
        "15.8.1 将回答视作一条轨迹",
        "先区分提示、前缀和当前动作。教材讨论强化学习，图中只演示监督微调时的答案掩码。",
        "tiny",
        "y[:, : PREFIX - 1] = -100",
        "把数字从四位改成三位，保留 ^ 和 =。这次应跳过几列才能留下首个答案字符？",
        "输入 ^408=804 时，等号在位置 4。跳过前 4 列，留下 8、0、4 和结束符。若跳过 5 列会漏掉 8。",
    ),
    "05": Reading(
        "45,024 个参数要存几份",
        ("memory", "optim"),
        "权重与梯度均为 FP32。如果每个参数还需要两个同样精度的状态，总共要预留多少字节？",
        "状态份数",
        (("无状态", 0), ("一份", 1), ("两份", 2)),
        mini.footprint,
        "每份都是 45,024 × 4 字节。这里数的是与参数等大的张量，AdamW 实测还含步数等小张量。激活、临时工作区和分配器开销也要另算。",
        COMPUTE + "memory-precision.html#sec-mp-anatomy",
        "13.4.1 训练步的显存构成",
        "分开统计随参数增长的常驻开销和随序列长度增长的激活。对照主实验里优化器的实测值。",
        "systems",
        "weights = sum(nbytes(p)",
        "把参数量翻倍，保持各份张量的精度不变。哪些开销可以据此直接翻倍，哪些还不能推断？",
        "权重、梯度和与参数等大的状态都翻倍。两份状态时，这三类张量合计 1,440,768 字节。临时工作区和激活还取决于模型结构、批量和序列长度。",
    ),
    "06": Reading(
        "新分数更高，旧分母怎么办",
        ("softmax", "tile"),
        "第一块只有一项，分数 2、值 10。第二块的值固定为 20。把新分数从 2 提到 5，旧项还能保留原来的权重吗？",
        "新分数",
        (("1", 1), ("2", 2), ("5", 5)),
        mini.online_softmax,
        "两项先减同一个最大值再取指数，最后除以权重之和。最大值上升时，旧分母和旧加权和要乘同一个修正系数，否则两块用的尺度不同。图中数值取近似，计算保留原精度。",
        "chapter_attention/attention-at-scale.html#分块在线-softmax",
        "10.5.2.1 分块在线 Softmax",
        "找到运行最大值、分母与加权和。教材记作 m、s、o，本周实现对应 m、z、u。",
        "systems",
        "correction = (m - new_m).exp()",
        "把新分数改成 12。用两项直接算一次 Softmax，再和分块结果核对。",
        "直接算 (10 × exp(2) + 20 × exp(12)) / (exp(2) + exp(12))，约为 19.9995。上下同除 exp(12) 就得到分块算法里的缩放，注意保留中间精度。",
    ),
    "07": Reading(
        "平均两个均值，什么时候会错",
        ("ddp", "weighting"),
        "共 8 枚有效词元。左边每枚的梯度是 1，右边每枚是 3。按进程平均和按词元平均会一直相同吗？把左边的数量从 4 改到 2 试试。",
        "左右分配",
        (("4 + 4", 4), ("2 + 6", 2), ("1 + 7", 1)),
        mini.split,
        "按进程平分时两边各占一半。按有效词元求均值时，若右边拿到 6 枚，就应占 6/8。主实验每条样本等长，所以也可以用样本数计算比例。",
        COMPUTE + "multiple-gpus.html#sec-mg-byhand",
        "13.5.2 手动实现数据并行",
        "教材从等大分片出发。再看本周代码怎样在 DDP 默认平均前给各进程的损失加权。",
        "systems",
        "_, scaled = backward(",
        "让左边拿 6 枚、右边拿 2 枚。先猜按词元的均值会落在 2 的哪一侧，再复算。",
        "按词元平均得到 (6 × 1 + 2 × 3) / 8 = 1.5，低于按进程平均的 2。左组的权重更大，结果就向 1 靠近。",
    ),
    "08": Reading(
        "同样 16 枚词元，谁最忙",
        ("moe", "balance"),
        "四个专家各处理一条队列，每枚词元只分给一个专家。把最忙专家的任务数从 4 增到 13，平均数会变吗？",
        "路由",
        (
            ("均分", "0123012301230123"),
            ("倾斜", "0000000011222333"),
            ("集中", "0000000000000123"),
        ),
        mini.route,
        "总数始终是 16，平均每位专家 4 枚。峰均比越高，任务越集中。该图只统计路由结果，真实耗时还取决于专家计算、通信和重叠。",
        "chapter_transformers/moe.html#sec-moe-init-load",
        "11.7.3.1 负载不均与正反馈",
        "找出路由偏好为何可能自我加强。先看分布，再判断需不需要均衡策略。",
        "systems",
        "counts = torch.bincount(",
        "自己写一串 16 个目标编号，让峰均比恰好为 1.5。能找到两种不同分配吗？",
        "每位专家平均 4 枚，所以最大负载必须是 6。负载 [6, 4, 3, 3] 或 [6, 5, 4, 1] 都可行，例如 0000001111222333 和 0000001111122223。",
    ),
    "09": Reading(
        "最后一枚输出进缓存了吗",
        ("kv", "decode"),
        "提示有 6 枚词元。第 1 次前向直接选出第 1 枚输出。到第 5 次前向结束，KV 里有 10 枚还是 11 枚？",
        "前向次数",
        (("第 1 次", 1), ("第 2 次", 2), ("第 5 次", 5)),
        mini.cache,
        "KV 记录的是已经送进模型的词元。刚选出的那一枚还在等下一次前向。教学模型每枚占 2 × 2 层 × 4 头 × 12 维 × 4 字节，合计 768 字节。",
        KV + "#sec-kv-cache-cached-forward",
        "11.3.1.1 带缓存的前向传播",
        "看新 K、V 在哪一行拼入历史缓存，再看主实验里选取下一枚词元的时机。",
        "tiny",
        "step = ids[:, -1:]",
        "再生成一枚。先算缓存比第 5 次多多少字节，再用第 6 次前向核对。",
        "第 6 次前向会把第 5 枚输出写入 KV，容量从 7,680 增至 8,448 字节，多 768 字节。这里假设遇到结束符仍继续做一次前向。",
    ),
    "10": Reading(
        "少用几位，0.25 还在吗",
        ("quant", "scale"),
        "两个权重 0.25 和 2.0 共用一个对称量化比例。把位宽从 8 降到 4，较小的权重会落到哪一格？",
        "整数位宽",
        (("8 位", 8), ("4 位", 4), ("3 位", 3)),
        mini.quantize,
        "4 位时，正整数上限是 2³ − 1 = 7。步长由最大绝对值除以上限得到。小数先舍入到整数格，再乘回步长。这里用浮点运算模拟量化，只检验误差。",
        "chapter_builders-guide/numerics.html#范围与精度",
        "5.5.1.1 范围与精度",
        "先读浮点格式的范围和精度。这里改用等间距的整数格，比较它们如何影响小权重。",
        "inference",
        "codes = (weight / scale)",
        "位宽固定为 4，把大权重改为 8。小权重完全没改，为什么它的反量化值也会变？",
        "4 位对称量化的正上限是 7。步长变成 8/7，0.25 除以步长只有 0.21875，舍入到 0。两项共享比例，大权重也决定了小权重的精度。",
    ),
    "11": Reading(
        "第三条请求何时能上场",
        ("batch", "engine"),
        "A、B、C 同时排队，两个槽位先给 A 和 B。A 要 6 轮，C 要 2 轮。缩短 B 后，C 最早在哪一轮开始？",
        "B 的长度",
        (("1 轮", 1), ("3 轮", 3), ("6 轮", 6)),
        mini.admit,
        "固定批次要等 A 和 B 都完成，连续批处理在下一轮就能填空。两条请求同时结束时，两种策略打平。每轮每条请求生成一枚，暂时忽略预填充和调度开销。",
        KV + "#sec-kv-cache-batching",
        "11.3.2.2 批处理解码",
        "教材解释合批怎样摊薄权重读取成本。这里固定两个槽位，单独看何时可以补入新请求。",
        "inference",
        "if continuous or not active:",
        "把 B 改成 5 轮。C 会提早几轮开始？再用主实验的 6 条请求找另一个例子。",
        "连续批处理在第 6 轮接纳 C，固定批次要等第 7 轮，提前 1 轮。主实验的前两条长度为 8 和 1，第三条就能从第 9 轮提前到第 2 轮。",
    ),
    "12": Reading(
        "首字变慢，后面也变慢了吗",
        ("ttft", "tpot", "queue"),
        "从发请求开始计时。排队结束后 8 毫秒收到首枚，之后每隔 3 毫秒到一枚。多等 12 毫秒，哪一项指标会跟着变？",
        "排队时间",
        (("0 ms", 0), ("12 ms", 12), ("24 ms", 24)),
        mini.latency,
        "TTFT 从发出请求算到第一枚到达。TPOT 用末枚和首枚之间的时差，除以 4 个间隔。这里只平移到达时间，真实服务还要核对原始请求和服务端记录。",
        COMPUTE + "performance-model.html#sec-perf-measuring",
        "13.1.2 为 GPU 代码计时",
        "对照计时起点和终点。教材测同步后的设备工作，本课测客户端收到内容的时刻，两组时间不能直接互换。",
        "service",
        "first = (times[0] - start)",
        "让后续间隔从 3 毫秒变成 5 毫秒，排队不变。重新计算 TTFT 与 TPOT，再想想该查哪个环节。",
        "以排队 12 毫秒为例，五枚到达时刻是 20、25、30、35、40 毫秒。TTFT 仍为 20 毫秒，TPOT 变成 5 毫秒。可先排查解码和逐枚传输，再用服务端计时区分它们。",
    ),
}


def examples(reading):
    """Only the small pure functions in mini_examples are evaluated, never learner code."""
    fn = reading.calculate
    for label, value in reading.cases:
        call = f"{reading.param} = {value!r}\nprint({fn.__name__}({reading.param}))"
        result = fn(value)
        yield {
            "label": label,
            "value": value,
            "result": result,
            "call": call,
            "output": str(result),
        }


def paired_clip(no, clips):
    (clip,) = (
        item for item in clips if item["id"] == CLIPS[no] and item["week"] == "w" + no
    )
    return clip


def notebook(no, reading, clips):
    clip = paired_clip(no, clips)
    watch = clip["route"].replace("-q", "-v")

    def cell(kind, text, name, **extra):
        return dict(
            cell_type=kind, id=name, metadata={}, source=text.splitlines(True), **extra
        )

    intro = (
        f"# W{no} · {reading.title}\n\n"
        f"[{clip['name']} · {clip['span']}]({clip['href']}) · [课内停点与练习]({SITE}#{watch})\n\n"
        f"{reading.ask}\n\n"
        "用 Python 3 依次运行下面的单元格，只用标准库。先读函数，再试一种输入，"
        "最后改变一个条件。此处的数字来自教学算例。"
    )
    cells = [
        cell("markdown", intro, "question"),
        cell(
            "code",
            inspect.getsource(reading.calculate).rstrip(),
            "definition",
            execution_count=1,
            outputs=[],
        ),
    ]
    for index, item in enumerate(examples(reading), 2):
        output = {
            "output_type": "stream",
            "name": "stdout",
            "text": [item["output"] + "\n"],
        }
        cells.append(
            cell(
                "code",
                f"# {reading.choice} · {item['label']}\n{item['call']}",
                f"case-{index - 1}",
                execution_count=index,
                outputs=[output],
            )
        )
    cells.append(
        cell(
            "markdown",
            f"## 看懂输出\n\n{OUTPUT_KEYS[no]}。{reading.lesson}\n\n"
            f"## 换一个条件\n\n{reading.try_it}\n\n"
            f"<details><summary>写完后核对</summary>\n\n{reading.check}\n\n</details>\n\n"
            f"## 对照阅读\n\n[《动手学深度学习》{reading.section}]({reading.link})　{reading.look_for}\n\n"
            f"[回到随堂图解]({SITE}#w{no}-figure) · "
            f"[动手实验]({SITE}#w{no}-C) · [课程源码](https://github.com/EthyleneC2H4/token-to-cluster/blob/main/labs/{reading.source}.py#L{line_number(reading)})",
            "recap",
        )
    )
    doc = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            }
        },
        "cells": cells,
    }
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


OUTPUT_KEYS = {
    "01": "依次输出输入串、目标串、选中的输入、对应的目标",
    "02": "列表依次记录三次反传后的梯度",
    "03": "列表记录恢复时、更新一步、更新两步后的权重",
    "04": "依次输出输入、掩码后的标签和有效标签数",
    "05": "依次输出单份权重、全部优化器状态和包含梯度的总字节数",
    "06": "依次输出旧项和新项未归一化的权重，以及归一化后的加权平均",
    "07": "依次输出右侧词元数、按进程平均的梯度、按词元平均的梯度",
    "08": "输出四个专家的负载列表和峰均比",
    "09": "依次输出已缓存的词元数、对应的字节数",
    "10": "依次输出量化步长、小权重的整数编码、还原值和绝对误差",
    "11": "依次输出固定批次与连续批处理下 C 的首轮编号，以及提前的轮数",
    "12": "依次输出五枚词元到达时刻、TTFT 和 TPOT，单位为毫秒",
}


def line_number(reading):
    lines = (
        (ROOT / "labs" / f"{reading.source}.py")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    (line,) = (n for n, text in enumerate(lines, 1) if reading.marker in text)
    return line


def sync_notebooks(check, clips):
    directory = ROOT / "notebooks"
    if not check:
        directory.mkdir(exist_ok=True)
    outputs = {
        f"{no}.ipynb": notebook(no, read, clips) for no, read in READINGS.items()
    }
    outputs["README.md"] = catalogue()
    for filename, text in outputs.items():
        path = directory / filename
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                raise ValueError(
                    f"笔记本 {filename} 需要同步，请先运行 python3 guide/build.py"
                )
        else:
            path.write_text(text, encoding="utf-8")
    return {name: text for name, text in outputs.items() if name.endswith(".ipynb")}


def lesson_figure(no, clips, template, highlight):
    clip = paired_clip(no, clips)
    reading = READINGS[no]
    return template(
        "reading",
        no=no,
        read=reading,
        cases=list(examples(reading)),
        watch=clip["route"].replace("-q", "-v"),
        lecture=clip["name"],
        definition=highlight(inspect.getsource(reading.calculate).rstrip()),
        meaning=OUTPUT_KEYS[no],
    )


def catalogue():
    rows = [
        "# 随堂图解与代码",
        "",
        "[返回课程](../README.md) · [交互版](https://ethylenec2h4.github.io/token-to-cluster/#figures)",
        "",
        "先猜结果，再点题目看图。每周择一例替换课内手算，无需增加课时。",
        "笔记本可在 GitHub 直接阅读，也可下载后在 Jupyter 中选择 Python 3 内核，从第一格开始运行。示例只使用标准库。",
        "图解按本课重新绘制，教材链接来自[《动手学深度学习》中文版](https://zh.d2l.ai/)。",
        "",
        "| 周 | 随堂图解 | Python 笔记本 | 教材选读 |",
        "|---|---|---|---|",
    ]
    for no, item in READINGS.items():
        rows.append(
            f"| [{no}](../weeks/{no}.md) | [{item.title}]({SITE}#w{no}-figure) | "
            f"[{no}.ipynb]({no}.ipynb) | [{item.section}]({item.link}) |"
        )
    return "\n".join(rows) + "\n"
