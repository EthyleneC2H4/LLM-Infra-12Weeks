"""Use the Markdown guide for reading, and the verified JSON for the interactive comparisons."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from lesson_links import anchor, fragment

ROOT = Path(__file__).resolve().parents[1]
RECORDS = "examples/ascend/cases.json"
TRACKS = {
    "engine": (
        "推理性能",
        "定位首枚延迟，判断缓存和跨机搬运值不值得。",
        ["align", "measure", "reuse", "split"],
    ),
    "training": (
        "训练与后训练",
        "对齐单步梯度，再判断通信等待和采样效率。",
        ["align", "train", "rollout"],
    ),
    "kernels": (
        "算子与通信",
        "检查访存边界，再从两进程走到跨阶段传输。",
        ["align", "tile", "train", "split"],
    ),
    "migration": (
        "模型适配",
        "提交最小复现、边界用例和一张服务回归表。",
        ["align", "tile", "measure"],
    ),
}


@dataclass(frozen=True)
class Job:
    week: str
    short: str
    source: str
    premise: str
    choices: tuple
    metrics: tuple
    readings: tuple
    prompt: str
    answer: str
    acceptance: str


JOBS = {
    "align": Job(
        "05",
        "迁移精度",
        "CPU 对照",
        "同一份 FP32 小批次，第二组只错开标签，第三组只调换输入列。先猜哪组能让分数完全相同而损失不同。",
        ("相同输入", "错位标签", "颠倒特征"),
        (("logits", "分数误差"), ("loss", "损失误差"), ("grad", "梯度误差")),
        (
            "检查管线的阴性对照。两个计算都在 CPU 上，零误差不能说明 NPU 已对齐。",
            "先看标签。logits 完全一样，第一处偏差出现在 loss，下一步应查标签移位、掩码与有效分母。",
            "分数已经不同。先比较输入每列的含义、顺序和权重布局，再定位首个异常算子。",
        ),
        "两个设备的分数相同而首步 loss 不同。写下要比较的两个张量，以及什么现象会让你改查算子。",
        "先比较送进交叉熵的标签和有效掩码，再核对 reduction 与有效词元数。若在固定输入和参数后，进入损失之前的 logits 已经分叉，再沿模块输出定位第一个偏差。",
        "能用两个反例定位第一处偏差，并写出金标准。",
    ),
    "measure": Job(
        "12",
        "服务压测",
        "W12 实测回放",
        "三组都输入 64 枚、输出 5 枚。开关指单请求内的 KV 缓存。首枚 ≤ 6 ms 且后续平均间隔 ≤ 0.30 ms 才算达标。并发更高会更好吗？",
        ("并发 1 · 开", "并发 4 · 开", "并发 4 · 关"),
        (
            ("goodput", "达标请求/秒"),
            ("ttft_p99", "P99 首枚 / ms"),
            ("hits", "达标数 / 192"),
        ),
        (
            "串行对照。记录 192 条请求的首枚时间，后两组保持相同的输入和输出长度。",
            "只提高并发。达标吞吐略升，但有 3 条越线。按 TTFT 排序，再到下方查看第 191 条。",
            "与第二组比较才只改了一项。关闭请求内 KV 后，重复计算使后续间隔变长。这里没有跨请求的前缀复用。",
        ),
        "保持 TPOT 上限 0.30 ms，首枚上限从 6 收紧到 5 ms。记录前两组各自的达标请求数、吞吐，以及下一步要控制的变量。",
        "并发 1 仍有 192 条达标，约 577.15 请求/秒。并发 4 只剩 16 条，约 52.52 请求/秒。固定输入和解码方式，在 1 与 4 之间补一个并发点，查同一请求的排队时间。该结论只对这批数据有效。",
        "能固定负载、复算同一请求的指标并解释阈值变化。",
    ),
    "reuse": Job(
        "09",
        "KV 复用",
        "Qwen 实测 + 搬运估算",
        "两条提示共享 368 枚完整块内的词元，共 8.625 MiB。试把有效带宽降到 16 MiB/s，猜一猜还值得从外部读回吗？",
        ("完整重算", "读回 1 GiB/s", "读回 16 MiB/s"),
        (
            ("reuse_path_ms", "整条路径 / ms"),
            ("transfer_ms", "额外搬运 / ms"),
            ("saved_ms", "节省 / ms"),
        ),
        (
            "基准是完整处理第二条请求。先验证两条路径的最后位置分数，再讨论复用策略。",
            "缓存已经生成。搬运与后缀计算串行相加，未包括排队；仅用这组 CPU 前向时间作参照。",
            "命中词元数和第二组相同，传输却超过了省下的计算。负节省表示直接重算更快。",
        ),
        "保持 8.625 MiB 和 1 ms 固定开销，将带宽改为 32 MiB/s。先估算哪条路径更快，再写出会推翻这个选择的实测条件。",
        "按随附样例，读回路径约为 116.841 + 1 + 8.625 ÷ 32 × 1000 = 387.37 ms，低于 435.10 ms。若多出的等待超过约 47.73 ms，或 NPU 重算更快，选择可能反转。",
        "能把连续命中、完整块、搬运时间和临界带宽算清楚。",
    ),
    "split": Job(
        "11",
        "分离部署",
        "串行阶段模拟",
        "4 条请求同时到达。P 用 8 ms 发首枚，D 在 KV 就绪后每 2 ms 发一枚。P、链路和 D 各自串行。看最后一条请求，延长传输会影响哪个间隔？",
        ("传输 1 ms", "传输 8 ms", "传输 16 ms"),
        (
            ("last_gap", "首个间隔 / ms"),
            ("last_ttft", "首枚 / ms"),
            ("last_tpot", "TPOT / ms"),
        ),
        (
            "看第四条请求。传输 1 ms，再算 2 ms 收到第二枚。四个间隔的平均值更小。",
            "链路耗时与每次预填充相同。没有额外传输排队，首个间隔已经达到 10 ms。",
            "第四条在 32 ms 收到首枚，72 ms 才拿到 KV。接口仍能很快返回第一枚，第二枚却要再等 42 ms。",
        ),
        "第三组改成每隔 16 ms 到一条，P 仍然直接返回首枚。第四条的首枚、第二枚在什么时候到？首个间隔还剩多少？",
        "第四条在 48 ms 到达，56 ms 发首枚，72 ms 传完，74 ms 发第二枚。首个间隔从 42 降至 18 ms，其中 16 ms 是搬运，2 ms 是生成。相对请求的 TTFT 为 8 ms。",
        "能区分首枚时间、交接间隔和后续平均时间。",
    ),
    "train": Job(
        "07",
        "梯度与通信",
        "双进程实测 + 时间线模拟",
        "两个进程分别在 5 和 11 ms 到达，传输需 3 ms。只把晚到者提前 6 ms，和只把传输压到 1 ms，哪个更有用？",
        ("基线", "消除到达差", "压缩传输"),
        (
            ("finish_ms", "结束时刻 / ms"),
            ("early_wait_ms", "先到者等待 / ms"),
            ("comm_ms", "传输 / ms"),
        ),
        (
            "先算梯度，再看耗时。rank 0 从第 5 ms 等到第 11 ms，随后传输 3 ms。",
            "只提前慢进程。通信本身仍用 3 ms，整个步骤却提前 6 ms 结束。",
            "只压缩传输。传输减少 2 ms，先到者仍要等 6 ms。两项优化的收益不同。",
        ),
        "把进程 0 的样本数从 2 改为 4，再改成 1。哪组会掩盖简单平均的错误？如果通信区间很长，还缺哪条时间线？",
        "4+4 时各占一半，简单平均恰好正确。1+7 时权重应为 1/8 和 7/8。再对齐两个 rank 的数据准备、反向结束和同一 collective 的到达时间，排查慢进程。",
        "能解释梯度归一化，并用时间线区分等待与传输。",
    ),
    "tile": Job(
        "06",
        "算子边界",
        "边界与缓冲区模拟",
        "长度 1,003，按每 16 项补齐。输出之后留 16 个保护位置。只检查有效的 1,003 项，会不会漏掉错误？",
        ("128 · 整组写回", "128 · 截断", "64 · 截断"),
        (
            ("double_buffer_bytes", "缓冲区 / B"),
            ("last_valid", "尾块有效项"),
            ("overwrites", "改写哨兵数"),
        ),
        (
            "1,003 项的结果全部正确，但哨兵有 5 个被覆盖。只验有效区域会放过这个错误。",
            "仍计算补齐后的局部块，只写 107 个有效位置；多余的 5 个位置留在缓冲区。",
            "缓冲区估算减半，循环从 8 轮增到 16 轮。是否更快要看实测，不能由容量推出。",
        ),
        "用长度 1008 和 1009 对照未保护写回。哨兵分别坏几个？给出一条保证合法写回的条件。",
        "1008 是 16 的倍数，未保护路径也会碰巧通过。1009 要补 15 项，未保护路径改写 15 个哨兵。写回范围须在 [start, min(start + tile, length)) 内。",
        "能提交至少三个边界用例，同时检查输出和保护区。",
    ),
    "rollout": Job(
        "04",
        "采样与更新",
        "Qwen RLOO 实测回放",
        "同一份 64 步 SFT 权重，三种温度都采 12 组，每组 6 个回答。多做几次有效更新，开发集就一定更好吗？",
        ("温度 1.0", "温度 1.6", "温度 3.0"),
        (
            ("effective", "实际更新 / 12"),
            ("skipped", "跳过组数"),
            ("route_correct", "路由全对 / 16"),
        ),
        (
            "12 组中只有 1 组出现不同奖励。先看逐组分数与跳过标记，再判断瓶颈。",
            "温度提高到 1.6，实际更新数仍没有增加。逐组检查生成结果的多样性和奖励分布。",
            "温度 3.0 产生更多有效更新，但开发集全对数反而少 1 条。训练系统指标必须配合质量指标。",
        ),
        "训练端版本 10，采样端版本依次为 7、8、9，只接收落后至多两版的样本。保留哪些？还要同时报告哪两类指标？",
        "保留 8、9，拒绝 7。报告每分钟实际更新、样本过期率等系统指标，同时给出固定开发集质量和奖励分布。版本筛选与同分跳过是两种不同原因。",
        "能区分样本生成数、有效更新数、策略版本与验证质量。",
    ),
}


def slo_inputs():
    """Keep only the numeric fields behind the SLO controls, never prompts or personal output."""
    groups = []
    for name, concurrency in [("cached", 1), ("cached", 4), ("plain", 4)]:

        def rows(kind, name=name, concurrency=concurrency):
            path = ROOT / "examples" / "w12" / f"w12-{name}-{kind}.csv"
            with path.open(encoding="utf-8", newline="") as stream:
                return [
                    r
                    for r in csv.DictReader(stream)
                    if int(r["input_tokens"]) == 64
                    and int(r["concurrency"]) == concurrency
                ]

        samples = []
        for r in rows("raw"):
            first, last, count = (
                float(r["ttft_ms"]),
                float(r["last_token_ms"]),
                int(r["token_count"]),
            )
            tpot = (last - first) / (count - 1) if count > 1 and last > first else None
            samples.append([first, tpot])
        groups.append(
            {
                "seconds": sum(float(r["wall_s"]) for r in rows("summary")),
                "times": samples,
            }
        )
    return groups


def case_lines(source):
    # Locate objects in a nested JSON report without relying on a particular indent width.
    from json import JSONDecoder

    decoder = JSONDecoder()
    points = {}
    pos = 0
    for key in JOBS:
        pos = source.index('"' + key + '"', pos)
        pos = source.index("[", pos) + 1
        points[key] = []
        for _ in range(3):
            pos = source.index("{", pos)
            _, end = decoder.raw_decode(source, pos)
            metric = JOBS[key].metrics[0][0]
            at = source.index(f'"{metric}":', pos, end)
            points[key].append(source.count("\n", 0, at) + 1)
            pos = end
    return points


def render_ascend(page, template, files, weeks):
    reports = json.loads(files[RECORDS])
    lines = case_lines(files[RECORDS])
    markers = page.select("a[name]")
    if list(reports) != list(JOBS) or [a["name"] for a in markers] != [
        *JOBS,
        "hardware",
    ]:
        raise ValueError("请对齐 Ascend.md、任务和复算记录")
    intro = page.h1.find_next_sibling("p").get_text(strip=True)
    hardware = fragment('<section id="as-machine" hidden></section>').section
    for node in list(markers[-1].parent.find_next_siblings()):
        hardware.append(node.extract())
    anchor(hardware.h3, "ascend-hardware")
    for command in hardware.select(".cmd"):
        command["data-linux"] = ""
    units = []
    info = {}
    for m in markers[:-1]:
        key = m["name"]
        job = JOBS[key]
        h = m.find_next("h2")
        anchor(h, "ascend-" + key)
        unit = fragment(
            f'<section class="as-unit" data-asc-unit="{key}" hidden></section>'
        ).section
        node = h
        while node and not node.select_one("a[name]"):
            following = node.find_next_sibling()
            unit.append(node.extract())
            node = following
        unit.select_one("p")["class"] = "as-video"
        unit.select_one("p a").insert(
            0,
            fragment(
                '<svg class="ic" aria-hidden="true"><use href="#i-play"></use></svg>'
            ),
        )
        command = unit.select_one(".cmd")
        values = reports[key]
        if len(values) != 3:
            raise ValueError("需要三组不同条件")
        largest = max(row[job.metrics[0][0]] for row in values)
        frames = []
        for i, row in enumerate(values):
            measures = []
            for field, label in job.metrics:
                val = row[field]
                value = (
                    f"{val:.4g}"
                    if type(val) is float and val != 0 and abs(val) < 0.1
                    else f"{val:.3f}".rstrip("0").rstrip(".")
                    if isinstance(val, float)
                    else str(val)
                )
                measures.append({"value": value, "label": label})
            frames.append(
                {
                    "numbers": measures,
                    "label": job.choices[i],
                    "line": lines[key][i],
                    "reading": job.readings[i],
                    "width": round(100 * row[job.metrics[0][0]] / largest, 2),
                }
            )
        command.insert_before(
            fragment(
                template("ascend-compare", key=key, job=job, frames=frames, rows=values)
            )
        )
        command.insert_before(
            fragment(
                '<p class="as-command-title">在<a href="#labs-root" data-root aria-haspopup="dialog">学习包根目录</a>复算三组</p>'
            )
        )
        if key == "measure":
            unit.select("details")[-1].insert_before(fragment(template("ascend-bench")))
        unit.append(fragment(template("ascend-finish", key=key, job=job)))
        info[key] = {
            "name": job.short,
            "title": h.get_text(strip=True),
            "week": job.week,
        }
        units.append(str(unit))
    page.clear()
    page.append(
        fragment(template("ascend", jobs=JOBS, weeks=weeks, tracks=TRACKS, intro=intro))
    )
    for rendered in units:
        page.append(fragment(rendered))
    page.append(hardware)
    return {
        "tracks": TRACKS,
        "jobs": info,
        "slo": slo_inputs(),
        "prefix": json.loads(files["examples/ascend/qwen-prefix.json"]),
    }
