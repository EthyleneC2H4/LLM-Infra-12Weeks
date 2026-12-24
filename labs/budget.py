"""W03 加练 · 相同的初始化、样本和顺序，只改变每次更新看多少条。"""

import json

import torch
from tiny import OUT, TinyLM, corpus, evaluate, init, rows
from training import train_step


def curve(batch: int, train: torch.Tensor, valid: torch.Tensor) -> dict:
    init(42)  # 两次都从相同参数开始。训练样本已在 main 中打乱过。
    model = TinyLM()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    targets_per_row = train.shape[1] - 1
    quarter = len(train) // 4

    def record(seen: int) -> dict:
        metrics = evaluate(model, valid)
        return {
            "tokens": seen * targets_per_row,
            "step": seen // batch,
            "answer_ce": metrics["answer_ce"],
            "exact": metrics["exact"],
        }

    if batch <= 0 or len(train) % 4 or quarter % batch:
        raise ValueError("每段需要包含整数个 batch，请换一个可整除的批大小")
    points = [record(0)]
    for start in range(0, len(train), batch):
        end = start + batch
        train_step(model, optimizer, train[start:end])
        if end % quarter == 0:
            points.append(record(end))
    return {"batch": batch, "points": points}


if __name__ == "__main__":
    train_ids, val_ids = corpus(42)
    train, valid = rows(train_ids), rows(val_ids)
    curves = [curve(batch, train, valid) for batch in (16, 32)]
    record = {"seed": 42, "lr": 0.003, "curves": curves, "torch": str(torch.__version__)}
    OUT.mkdir(exist_ok=True)
    (OUT / "budget.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print("目标 token 数   batch=16 答案 CE   batch=32 答案 CE")
    for small, large in zip(curves[0]["points"], curves[1]["points"], strict=True):
        print(
            f"{small['tokens']:>11}   {small['answer_ce']:>16.5f}   {large['answer_ce']:>16.5f}"
        )
