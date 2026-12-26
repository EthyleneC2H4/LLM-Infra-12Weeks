"""W10 加练。只放大第二行的一个数，观察第一行是否仍能还原。"""

import json

import torch
from inference import fake_quant
from tiny import OUT


def experiment():
    fixed = [-1.0, -0.5, 0.25, 0.75]
    cases = []
    for peak in (1, 32):
        weight = torch.tensor([fixed, [peak, 0.5, 0.25, -0.25]])
        case = {"peak": peak}
        for name, rowwise in [("per_tensor", False), ("per_row", True)]:
            restored, _ = fake_quant(weight, bits=4, rowwise=rowwise)
            # 两组都只看第一行，刻意不把被放大的数算进误差。
            case[name] = [round(x, 5) for x in restored[0].tolist()]
            case[name + "_mae"] = round((restored[0] - weight[0]).abs().mean().item(), 6)
        cases.append(case)
    return {"bits": 4, "first_row": fixed, "cases": cases}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    report = json.dumps(experiment(), indent=2, allow_nan=False)
    (OUT / "outlier.json").write_text(report + "\n", encoding="utf-8")
    print(report)
    print("已写入 results/outlier.json")
