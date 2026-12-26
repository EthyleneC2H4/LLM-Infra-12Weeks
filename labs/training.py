"""W01–04 · 从标签对齐、过拟合和断点恢复，到只训练低秩增量。"""

import copy
import math

import torch
from tiny import (
    OUT,
    PREFIX,
    VOCAB,
    TinyLM,
    corpus,
    decode,
    evaluate,
    init,
    loss,
    record,
    rows,
    targets,
)
from torch import nn


def w01(number=4082):
    data = rows([number, (number + 1) % 10000])
    x, y = targets(data)
    init()
    model = TinyLM().eval()
    with torch.inference_mode():
        logits, _ = model(x)
        other = x.clone()
        other[:, PREFIX:] = (other[:, PREFIX:] + 1) % 10
        logits2, _ = model(other)
    err = (logits[:, :PREFIX] - logits2[:, :PREFIX]).abs().max().item()
    assert torch.equal(x[:, 1:], y[:, :-1]) and err < 1e-6
    return {
        "record": record(number),
        "vocab": VOCAB,
        "x": decode(x[0]),
        "y": decode(y[0]),
        "pairs": [
            f"{i} {decode([a])}→{decode([b])}" for i, (a, b) in enumerate(zip(x[0], y[0]))
        ],
        "input_shape": list(x.shape),
        "logits_shape": list(logits.shape),
        "first_answer_index": PREFIX - 1,
        "future_change_max_abs": err,
        "initial_ce": round(loss(logits, y).item(), 5),
    }


def train_step(net, opt, data, masked=False):
    x, y = targets(data, answer_only=masked)
    opt.zero_grad(set_to_none=True)
    ce = loss(net(x)[0], y)
    ce.backward()
    grad_norm = nn.utils.clip_grad_norm_(net.parameters(), 1.0)
    opt.step()
    return {"ce": round(ce.item(), 5), "grad_norm": round(grad_norm.item(), 5)}


def w02(steps=60, lr=0.004):
    init()
    net = TinyLM()
    opt = torch.optim.AdamW(net.parameters(), lr=lr)
    train, val = corpus()
    mini, held = rows(train[:8]), rows(val[:32])
    before = evaluate(net, mini)
    log = {}
    for s in range(1, steps + 1):
        out = train_step(net, opt, mini)
        if s in (1, 5, 10, 20, steps):
            log[str(s)] = out
    after = evaluate(net, mini)
    assert math.isfinite(after["all_ce"])
    return {
        "steps": steps,
        "lr": lr,
        "before": before,
        "loss_before_update": log,
        "train": after,
        "held_out": evaluate(net, held),
    }


def save(path, net, opt, rng, step, seed):
    # 此实验只使用 CPU、固定学习率和独立 batch 采样器。
    torch.save(
        {
            "net": net.state_dict(),
            "opt": opt.state_dict(),
            "step": step,
            "batch_rng": rng.get_state(),
            "torch_rng": torch.get_rng_state(),
            "seed": seed,
            "vocab": VOCAB,
        },
        path,
    )


def restored(path, reset_opt=False):
    ck = torch.load(path, weights_only=True, map_location="cpu")
    assert ck["vocab"] == VOCAB
    net = TinyLM()
    net.load_state_dict(ck["net"])
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    if not reset_opt:
        opt.load_state_dict(ck["opt"])
    rng = torch.Generator()
    rng.set_state(ck["batch_rng"])
    torch.set_rng_state(ck["torch_rng"])
    return net, opt, rng, ck["step"]


def w03(steps=140, seed=42, reset_opt=False, save_to=None):
    init(seed)
    pool, held_out = corpus(seed)
    boundary = len(pool)
    # 制造 32 条能被精确去重去掉的重复样本，演示先去重再分割。
    raw_ids = pool + held_out + pool[:32]
    before = len(set(raw_ids[:boundary]) & set(raw_ids[boundary:]))
    unique = list(dict.fromkeys(raw_ids))
    numbers, val = unique[:boundary], unique[boundary:]
    assert not set(numbers) & set(val)
    train, valid = rows(numbers), rows(val)
    net = TinyLM()
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    rng = torch.Generator().manual_seed(seed + 1)
    # 阶段验收可另存一套权重，让下游课程继续使用默认基座。
    directory = OUT if save_to is None else save_to
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "w03-mid.pt"

    def run(net, opt, rng, start, end):
        for step in range(start, end):
            ids = torch.randint(len(train), (32,), generator=rng)
            train_step(net, opt, train[ids])

    start_metrics = evaluate(net, valid)
    run(net, opt, rng, 0, steps // 2)
    save(path, net, opt, rng, steps // 2, seed)
    run(net, opt, rng, steps // 2, steps)
    other, opt2, rng2, s = restored(path, reset_opt)
    run(other, opt2, rng2, s, steps)
    err = max((a - b).abs().max().item() for a, b in zip(net.parameters(), other.parameters()))
    if not reset_opt:
        assert err < 1e-6, f"恢复误差过大 {err}"
    # 下游使用连续训练所得权重。故障注入只影响对照分支。
    final = directory / "w03-base.pt"
    save(final, net, opt, rng, steps, seed)
    return {
        "steps": steps,
        "seed": seed,
        "records_raw": len(raw_ids),
        "unique": len(unique),
        "leaked_ids_before": before,
        "leaked_ids_after": len(set(numbers) & set(val)),
        "split": [len(numbers), len(val)],
        "validation_0": start_metrics,
        "train": evaluate(net, train[:256]),
        "validation": evaluate(net, valid),
        "resume_step": s,
        "reset_opt": reset_opt,
        "resume_max_abs": err,
        "resumed_validation": evaluate(other, valid),
        "checkpoint": final.relative_to(OUT.parent).as_posix(),
    }


def base():
    path = OUT / "w03-base.pt"
    if not path.exists():
        print("尚无 W03 权重，先用默认参数训练一次。可随后用 W03 覆盖。")
        # 从推理实验直接开始时，外层可能关闭了梯度。只在补训基座时切回训练上下文。
        # 隔离补训使用的随机数，保证 W04 的 LoRA 初始化不受有无快照影响。
        with (
            torch.inference_mode(False),
            torch.enable_grad(),
            torch.random.fork_rng(devices=[]),
        ):
            w03()
    ck = torch.load(path, weights_only=True, map_location="cpu")
    assert ck["vocab"] == VOCAB
    net = TinyLM()
    net.load_state_dict(ck["net"])
    return net.eval(), ck["seed"], ck["step"]


class LowRank(nn.Module):
    """一层冻结的 Linear 加 BA。缩放 alpha / r 固定为 1。"""

    def __init__(self, layer, rank):
        super().__init__()
        self.frozen = layer
        self.a = nn.Linear(layer.in_features, rank, bias=False)
        self.b = nn.Linear(rank, layer.out_features, bias=False)
        nn.init.zeros_(self.b.weight)

    def forward(self, x):
        return self.frozen(x) + self.b(self.a(x))


def w04(rank=8, steps=100):
    init()
    net, seed, base_steps = base()
    original = copy.deepcopy(net)
    train_ids, val_ids = corpus(seed)
    train = rows(train_ids, reverse=True)
    val = rows(val_ids, reverse=True)
    old = rows(val_ids)
    net.requires_grad_(False)
    for block in net.blocks:
        block.qkv = LowRank(block.qkv, rank)
        block.out = LowRank(block.out, rank)
    tunable = [p for p in net.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(tunable, lr=0.008)
    before = evaluate(net, val)
    old_before = evaluate(original, old)
    assert old_before == evaluate(net, old)
    rng = torch.Generator().manual_seed(seed + 2)
    for _ in range(steps):
        train_step(
            net, opt, train[torch.randint(len(train), (32,), generator=rng)], masked=True
        )
    # 核实基座没动。LoRA 包装让部分参数名多出 frozen. 一段。
    for name, p in net.named_parameters():
        if not p.requires_grad:
            assert torch.equal(p, original.get_parameter(name.replace("frozen.", "")))
    labelled = (targets(val, True)[1][0] != -100).sum().item()
    return {
        "rank": rank,
        "base_steps": base_steps,
        "seed": seed,
        "steps": steps,
        "trainable": sum(p.numel() for p in tunable),
        "frozen": sum(p.numel() for p in original.parameters()),
        "base_changed": False,
        "labels_per_example": labelled,
        "new_example": decode(val[0]),
        "reverse_before": before,
        "reverse_after": evaluate(net, val),
        "copy_before": old_before,
        "copy_after": evaluate(net, old),
    }
