"""用 8 个位置观察 YoCo 的可见范围。只在显式指定 --official 时调用上游参考函数。"""

import argparse
import json


def visibility(length=8, window=3, keep=5):
    """每个查询只能看自己及更早的键，同时满足滑窗和末尾保留区两道限制。"""
    if not 1 <= window <= keep <= length:
        raise ValueError("这个小例子要求 1 ≤ 窗口 ≤ 保留长度 ≤ 序列长度")
    suffix_start = length - keep
    visible = []
    for pos in range(length):
        recent = range(max(0, pos - window + 1), pos + 1)
        visible.append([key for key in recent if key >= suffix_start])
    return {"window": window, "keep": keep, "visible": visible}


def check_official(example):
    """使用固定版示例的纯 Python 参考函数，不加载引擎、设备扩展或权重。"""
    try:
        from upstream.DeepInfer.examples.yoco.yoco_equiv import (
            SeqSpec,
            _reference_visible,
        )
    except ImportError as exc:
        raise ValueError(
            "请先按 DeepInfer.md 准备 upstream/DeepInfer，再在学习包根目录运行 "
            "python3 -S -m labs.deepinfer_yoco --official"
        ) from exc
    length = len(example["visible"])
    whole_prompt = SeqSpec(N=length, q_start=0, q_len=length)
    for pos, keys in enumerate(example["visible"]):
        reference = _reference_visible(whole_prompt, pos, example["keep"], example["window"])
        if keys != reference:
            raise ValueError(f"位置 {pos} 不一致，教学结果 {keys}，官方参考 {reference}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official", action="store_true", help="逐行核对本机官方源码")
    args = parser.parse_args()
    demo = visibility()
    if args.official:
        try:
            check_official(demo)
        except ValueError as error:
            parser.error(str(error))
        print(f"{len(demo['visible'])} 个查询位置均与官方参考函数一致")
    else:
        print(json.dumps(demo, indent=2))
