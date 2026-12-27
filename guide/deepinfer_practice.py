"""DeepInfer 随看随练。起点沿用播放器时间，数字来自同一组命令的标准输出。"""

import csv
import math

# 每题有三个选项。反馈解释所选的那一步，允许改选，不代替课尾验收。
CHOICES = {
    2603: (
        "B",
        [
            ("会", "还要看 and 右边。引擎类型是否满足 != PROMPT？"),
            ("不会", "PROMPT 不满足第二个条件。定位到第 75 行就能判断。"),
            ("还要知道卡数", "先只看给 use_cuda_graph 赋值的这一行，里面用到了卡数吗？"),
        ],
    ),
    4426: (
        "C",
        [
            ("E2 和 E4", "E2 确实换了槽，但原来就在卡 0。先把本卡能复制的划掉。"),
            ("E5 和 E4", "这是视频中的原方案。再看题目，第一格已经改为 E2。"),
            ("只有 E4", "E1 留在原位，E2 在卡内移动，只有 E4 要从卡 1 接收。"),
        ],
    ),
    3900: (
        "C",
        [
            ("130 格", "你用了旧版的 1 + 1。再读一次 get_runtime_backtracking_tokens 的参数。"),
            ("132 格", "你代入了本次的宽度 1。沿 get_max_nextn 找到模型允许的最大值。"),
            ("144 格", "本次仍开启草稿，按最大宽度 5 留位。128 + 3 × 5 + 1 = 144。"),
        ],
    ),
    6224: (
        "A",
        [
            ("129 个", "这条检查只要求覆盖窗口和业务回退量，128 + 1 = 129。"),
            ("140 个", "140 是命令行开关带来的一个取值。找 assert 左侧决定的下限。"),
            ("144 个", "144 对应推理环容量。这里要保留的是预填充末尾的查询。"),
        ],
    ),
    5190: (
        "B",
        [
            ("80 B", "码值占 80 B。还有几组 32 个值，各需要多少缩放字节？"),
            ("85 B", "160 ÷ 2 = 80 个码值字节，另有 160 ÷ 32 = 5 个缩放字节。"),
            ("90 B", "每 16 项一组用于另一种主缓存格式。重新看索引缓存的分组大小。"),
        ],
    ),
    3291: (
        "A",
        [
            ("第 1 轮", "先发起本轮前向，再处理上一轮。第 2 轮自己的结果仍待回收。"),
            ("第 2 轮", "那对应同步路径。打开异步后，prev_step_state 何时才被替换？"),
            ("两轮都不处理", "第一轮进入时才没有旧状态。第二轮已经能取到上一轮的状态。"),
        ],
    ),
    5744: (
        "B",
        [
            ("7 / 12", "两边都混入了主模型 token。数一数有几对非空计数。"),
            ("5 / 10", "两个非空对各扣一枚，分子为 4 + 3 − 2，分母为 6 + 6 − 2。"),
            ("4 / 9", "0:0 没有携带主模型 token。这一对直接跳过，不再扣一次。"),
        ],
    ),
    7207: (
        "A",
        [
            ("60 枚", "每步 1 + 5 × 0.4 = 3 枚。每秒 20 步，约为每用户 60 枚。"),
            ("120 枚", "这相当于所有草稿都通过。每步的主模型 token 和草稿要分别计。"),
            ("240 枚", "你已经乘了请求数并除以 CP。退回一步，题目只问单个用户。"),
        ],
    ),
    7785: (
        "C",
        [
            ("AIME 的多次评分", "评分记录回答了做对多少题。它没有给出首个 token 的到达时刻。"),
            ("两行解码步速", "稳态平均值没有排队和首字时钟，也没有逐请求记录。"),
            ("逐请求的排队与首字时间", "要在同一个请求上配对两项时间，再看排队占比。"),
        ],
    ),
}

SAMPLE = "examples/deepinfer/walkthrough.json"
RAW = "examples/w12/w12-cached-raw.csv"
CAPTIONS = {
    2603: "8 张卡 · 改变每组的卡数",
    4426: "卡 0 的三个新槽位 · 按顺序读",
    3900: "推理环 · 同一模型，仅改变草稿设置",
    6224: "提示总长 32,768 · 左侧为已缓存前缀",
    5190: "索引缓存 · 一条向量的字节数",
    3291: "异步执行 · 逐步回收两轮结果",
    5744: "非空对各扣除一枚主模型 token",
    7785: "同一组请求 · 分别找两列的第 95 百分位",
}


def measured_rows(text):
    """与 W12 diagnose.py 使用同一组数据。展示两种排序选中的完整配对。"""
    group = [
        row
        for row in csv.DictReader(text.splitlines())
        if (row["run"], row["input_tokens"], row["concurrency"], row["cache"])
        == ("1", "64", "4", "True")
    ]
    rank = math.ceil(0.95 * len(group))
    for field, label in [("ttft_ms", "按首字时间排序"), ("queue_ms", "按排队时间排序")]:
        row = sorted(group, key=lambda r: float(r[field]))[rank - 1]
        yield {
            "label": label,
            "request": row["request"],
            "queue": round(float(row["queue_ms"]), 3),
            "first": round(float(row["ttft_ms"]), 3),
            "rank": rank,
            "total": len(group),
            "csv": ",".join(row.values()),
        }


def experiment(start, commands, outputs, files):
    """把真实输出投影到三列，保留指向命令与完整 JSON 的链接。"""
    cases = []

    def add(label, columns, command):
        cases.append({"label": label, "columns": columns, "command": command})

    def experts(numbers):
        return "、".join(f"E{n}" for n in numbers) or "无"

    for command in commands:
        row = outputs[command]
        if start == 2603:
            add(
                f"CP = {row['cp']}",
                [
                    ("上下文并行", row["cp"]),
                    ("数据并行", row["dp"]),
                    ("设备总数", row["world_size"]),
                ],
                command,
            )
        elif start == 4426:
            slots = command.split()[-1].split(",")
            add(
                " · ".join("E" + n for n in slots),
                [
                    ("原位保留", experts(row["keep"])),
                    ("卡内复制", experts(row["local_copy"])),
                    ("从卡 1 接收", experts(row["from_rank1"])),
                ],
                command,
            )
        elif start == 3900:
            n = row["nextn"]
            add(
                f"草稿宽度 {n}" if n else "关闭草稿",
                [
                    ("窗口", 128),
                    ("视频版槽数", row["video_slots"]),
                    ("课程版槽数", row["runtime_slots"]),
                ],
                command,
            )
        elif start == 6224:
            add(
                f"未命中 {row['uncached_tokens']:,}",
                [
                    ("已缓存", f"{row['cached_tokens']:,}"),
                    ("要计算", f"{row['uncached_tokens']:,}"),
                    ("批预算", f"{row['aligned_prefill_tokens']:,}"),
                ],
                command,
            )
            cases[-1]["cached_pct"] = (
                100 * row["cached_tokens"] / (row["cached_tokens"] + row["uncached_tokens"])
            )
        elif start == 5190:
            add(
                f"{row['index_dim']} 维",
                [
                    ("码值", f"{row['index_payload']} B"),
                    ("缩放", f"{row['index_scales']} B"),
                    ("索引合计", f"{row['index_bytes']} B"),
                ],
                command,
            )
        elif start == 3291:
            for i, event in enumerate(row["events"], 1):
                flush = event["phase"] == "flush"
                add(
                    "排空" if flush else f"第 {i} 轮",
                    [
                        ("发起前向", "无" if flush else i),
                        ("回收轮号", event["collect"] or "无"),
                        ("还在途", event["in_flight"] or "无"),
                    ],
                    command,
                )
        elif start == 5744:
            rate = row["accept_rate"]
            add(
                command.partition("--counts ")[2] or "6:4,0:0,6:3",
                [
                    ("草稿", row["drafted"]),
                    ("接受", row["accepted"]),
                    ("接受率", f"{rate:.0%}" if rate is not None else "无定义"),
                ],
                command,
            )
        elif start == 7785:
            for selected in measured_rows(files[RAW]):
                add(
                    selected["label"],
                    [
                        (
                            f"第 {selected['rank']}/{selected['total']} 条",
                            f"请求 {selected['request']}",
                        ),
                        ("首字", f"{selected['first']} ms"),
                        ("排队", f"{selected['queue']} ms"),
                    ],
                    command,
                )
                cases[-1]["csv"] = selected["csv"]
        elif start == 7207:
            # 本段另有连续滑杆。仍能按每行参数查看完整命令输出。
            add(
                f"第 {command.split('--row ')[1].split()[0]} 行 · {row['assumed_acceptance']:.0%}",
                [],
                command,
            )
        else:
            raise ValueError(f"缺少第 {start} 秒的练习映射")
    return cases
