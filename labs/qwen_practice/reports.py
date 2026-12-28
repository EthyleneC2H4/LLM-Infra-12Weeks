"""只比较同一组问题。不同实验批次用不同 --run 名称隔离。"""

import json
from pathlib import Path


def read(path):
    if not path.is_file():
        raise ValueError(f"缺少 {path.parent.name}/{path.name}，请先完成对应步骤")
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def compare(root, stages, split):
    summaries = []
    task = None
    for stage in stages:
        data = read(root / stage / ("report.json" if split == "dev" else "test.json"))
        if task is None:
            task = data["task"]
        if data["stage"] != stage or data["split"] != split or data["task"] != task:
            raise ValueError("报告的阶段、题目或数据划分不一致")
        summaries.append({"stage": stage, **data["metrics"]})
    return summaries
