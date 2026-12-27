"""DeepInfer 阅读课的纸笔实验。仅需标准库，不加载引擎、模型或设备。

跟读 deepseek-ai/DeepInfer cdd32f0。滑窗实验同时对照视频版本 9bd9cf2，出处见 DeepInfer.md。
打印到标准输出，读取真机 JSONL 时只报告计算字段，不转存原始记录。
"""

import argparse
import json
import math
from pathlib import Path


def topology(ep=8, cp=1, dp=None):
    """只核对 examples/offline_inference.py 的并行度算式，不判断机器能否装下模型。"""
    if ep < 1 or cp < 1 or (dp is not None and dp < 1):
        raise ValueError("EP、CP 和 DP 必须为正整数")
    if dp is None:
        dp = max(ep // cp, 1)
    world = dp * cp
    if world % ep:
        raise ValueError(f"DP × CP = {world} 不能被 EP = {ep} 整除，检查 --ep、--cp、--dp")
    return {"ep": ep, "cp": cp, "dp": dp, "world_size": world}


def placement(slots):
    """卡 0 原有 E0、E1、E2，卡 1 有 E3、E4、E5。仅追踪卡 0 需要的权重。"""
    try:
        wanted = [int(item) for item in slots.split(",")]
    except ValueError as exc:
        raise ValueError("--placement 按新槽位依次填专家编号，例如 5,1,4") from exc
    if len(wanted) != 3 or len(set(wanted)) != 3 or not set(wanted) <= set(range(6)):
        raise ValueError("--placement 双卡单副本练习需要 3 个互不相同的 0–5 编号")

    original = [0, 1, 2]
    plan = {"keep": [], "local_copy": [], "from_rank1": []}
    for slot, expert in enumerate(wanted):
        if original[slot] == expert:
            plan["keep"].append(expert)
        elif expert in original:
            plan["local_copy"].append(expert)
        else:
            plan["from_rank1"].append(expert)
    return plan


def prefill(context=32768, uncached=4096, cp=1, batch=32768):
    """对照 benchmark.py。区分一个请求的未缓存后缀和一次批处理的总预算。"""
    if not 2 <= uncached <= context:
        raise ValueError("请满足 2 <= uncached <= context")
    if cp < 1:
        raise ValueError("cp 必须大于 0")
    alignment = 2 * cp if cp > 1 else 1
    aligned = batch // alignment * alignment
    if aligned <= 0:
        raise ValueError("batch 小于最小对齐粒度")
    return {
        "cached_tokens": context - uncached,
        "uncached_tokens": uncached,
        "alignment": alignment,
        "aligned_prefill_tokens": aligned,
    }


def swa_slots(nextn):
    """比较推理环的槽数与 YoCo 预填充时保留的末尾查询数。参数见第 9 周。"""
    window, max_nextn, business = 128, 5, 1
    if not 0 <= nextn <= max_nextn:
        raise ValueError("--nextn 取 0–5。0 关闭草稿，本例模型最大宽度为 5")
    # 旧版按本次宽度。新版开启草稿时，给两轮主模型和一轮草稿都留足空间。
    old_allowance = nextn + 1
    new_allowance = 3 * max_nextn + 1 if nextn > 0 else 1
    # 视频版的两条检查共用同一回退量，课程版的 YoCo 下限只计业务回退。
    video_history = window + max(business, old_allowance)
    return {
        "nextn": nextn,
        "video_slots": video_history,
        "runtime_slots": window + max(business, new_allowance),
        "video_min_keep": video_history,
        "min_keep": window + business,
        "keep_tokens": 140,  # benchmark.py 显式传 --yoco_clip 且省略数值
    }


def storage(index_dim=128):
    """每条向量的格式账本。不同层、压缩率和使用位置不能直接相加。"""
    if index_dim < 32 or index_dim % 32:
        raise ValueError("练习需要 index_dim 是 32 的正整数倍")
    return {
        "index_dim": index_dim,
        "index_payload": index_dim // 2,
        "index_scales": index_dim // 32,
        "index_bytes": index_dim // 2 + index_dim // 32,
        "main_bytes": 512 // 2 + 512 // 16,
        "swa_bytes": 512 + 16,
    }


def pipeline(rounds):
    """异步路径中每轮都提交有效工作。只记轮次，不模拟设备计时或 token 数。"""
    if not 1 <= rounds <= 20:
        raise ValueError("--rounds 请选择 1–20 轮，方便逐行检查")
    pending = None
    events = []
    for current in range(1, rounds + 1):
        events.append({"phase": "step", "collect": pending, "in_flight": current})
        pending = current
    events.append({"phase": "flush", "collect": pending, "in_flight": None})
    return {"events": events}


def acceptance(counts="6:4,0:0,6:3"):
    """每对输入为 draft_tok:accept_tok。每个非空计数都含一枚主模型 token。"""
    drafted = accepted = 0
    for item in counts.split(","):
        try:
            total, kept = map(int, item.split(":"))
        except ValueError as exc:
            raise ValueError("按 draft_tok:accept_tok 输入，例如 6:4,0:0,6:3") from exc
        if total == kept == 0:
            continue
        if not 1 <= kept <= total:
            raise ValueError("非空对需要满足 1 <= accept_tok <= draft_tok")
        drafted += total - 1
        accepted += kept - 1
    return {
        "drafted": drafted,
        "accepted": accepted,
        "accept_rate": accepted / drafted if drafted else None,
    }


def read_row(path, row):
    if row < 1:
        raise ValueError("--row 从 1 开始")
    with path.open(encoding="utf-8") as stream:
        records = (line for line in stream if line.strip())
        for number, line in enumerate(records, 1):
            if number == row:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError("每行应是一个 JSON 对象")
                return record
    raise ValueError(f"报告没有第 {row} 条记录")


def decode_report(record, rate=None):
    """复算官方满接受指标。只有固定长度验证才按给定接受率估算输出。"""
    required = ["decode_avg_sps", "decode_num_requests", "cp", "nextn", "mtp_varlen"]
    for key in required:
        if key not in record:
            raise ValueError(f"缺少 {key}，请选择包含稳态 decode 数据的记录")
    sps, requests, cp, nextn, variable = (record[key] for key in required)
    if type(sps) not in (float, int) or not math.isfinite(sps) or sps <= 0:
        raise ValueError("decode_avg_sps 应为正的有限数")
    if (
        any(type(n) is not int or n < 1 for n in (requests, cp))
        or type(nextn) is not int
        or nextn < 0
    ):
        raise ValueError("请求数、cp 应为正整数，nextn 应为非负整数")
    if type(variable) not in (bool, int) or variable not in (0, 1):
        raise ValueError("mtp_varlen 只能是布尔值或 0、1")
    if rate is not None and not 0 <= rate <= 1:
        raise ValueError("--acceptance 需要在 0 与 1 之间")
    if variable and rate is not None:
        raise ValueError("VARLEN 已生效，不能再按固定长度的接受率公式换算")
    full = sps * requests * (1 + nextn) / cp
    output = None if rate is None else sps * (1 + nextn * rate)
    reported = record.get("decode_tokens_per_s_per_gpu")
    if reported is not None and (
        type(reported) not in (int, float) or not math.isfinite(reported) or reported < 0
    ):
        raise ValueError("报告的 decode 吞吐值无效")
    return {
        "full_tps_per_device": full,
        "matches_report": None
        if reported is None
        else math.isclose(full, reported, rel_tol=1e-6),
        "assumed_acceptance": rate,
        "estimated_tps_per_user": output,
        "estimated_tps_per_device": None if output is None else output * requests / cp,
    }


def benchmark(jsonl=None, row=1, acceptance=None):
    if jsonl:
        report = read_row(jsonl, row)
        source = "teaching_example" if report.get("teaching_example") is True else "input_jsonl"
    else:
        if row != 1:
            raise ValueError("--row 需要与 --jsonl 一起使用")
        # 故意使用便于心算的虚构数据，不代表设备性能。
        report = {
            "decode_avg_sps": 20,
            "decode_num_requests": 8,
            "cp": 2,
            "nextn": 5,
            "mtp_varlen": False,
        }
        source = "teaching_example"
    return {"source": source, **decode_report(report, acceptance)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    lessons = parser.add_subparsers(dest="week", required=True)
    parallel = lessons.add_parser(
        "08", help="并行分组与专家搬运", argument_default=argparse.SUPPRESS
    )
    parallel.add_argument("--ep", type=int, help="专家并行度，默认 8")
    parallel.add_argument("--cp", type=int, help="上下文并行度，默认 1")
    parallel.add_argument("--dp", type=int, help="数据并行度，默认由 EP、CP 推算")
    parallel.add_argument("--placement", help="单独推演卡 0 的新槽位，例如 5,1,4")
    prefix = lessons.add_parser(
        "09", help="前缀、对齐与滑窗", argument_default=argparse.SUPPRESS
    )
    prefix.add_argument("--context", type=int, help="提示总长，默认 32768")
    prefix.add_argument("--uncached", type=int, help="未缓存的后缀长度，默认 4096")
    prefix.add_argument("--cp", type=int, help="上下文并行度，默认 1")
    prefix.add_argument("--batch", type=int, help="批预算，默认 32768")
    prefix.add_argument("--nextn", type=int, help="单独对照两版滑窗，草稿宽度取 0–5")
    lessons.add_parser("10", help="FP4 账本").add_argument("--index-dim", type=int, default=128)
    worker = lessons.add_parser(
        "11", help="回收顺序与草稿接受率", argument_default=argparse.SUPPRESS
    )
    worker.add_argument("--counts", help="draft_tok:accept_tok，默认 6:4,0:0,6:3")
    worker.add_argument("--rounds", type=int, help="单独推演异步回收，含末尾排空")
    bench = lessons.add_parser("12", help="复算 benchmark.py 的 JSONL")
    bench.add_argument("--jsonl", type=Path)
    bench.add_argument("--row", type=int, default=1)
    bench.add_argument("--acceptance", type=float)
    args = vars(parser.parse_args())
    week = args.pop("week")
    run = {"08": topology, "09": prefill, "10": storage, "11": acceptance, "12": benchmark}[
        week
    ]
    # 每次只变一个实验，防止附带的选项被悄悄忽略。
    extra = {"placement": placement, "nextn": swa_slots, "rounds": pipeline}
    try:
        experiment = next((name for name in extra if name in args), None)
        if experiment:
            if len(args) != 1:
                parser.error(f"--{experiment} 是独立练习，请和其他选项分两次运行")
            data = extra[experiment](args[experiment])
        else:
            data = run(**args)
        print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
