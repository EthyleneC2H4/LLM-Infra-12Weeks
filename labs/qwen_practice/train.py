"""一次只改一种监督信号。DPO、RLOO 各自从同一份 SFT 适配器重新开始。"""

import random
from dataclasses import replace

import torch
import torch.nn.functional as F
from peft import LoraConfig, PeftModel, get_peft_model

from .engine import encode, pack, sample_group
from .task import advantages, reward, tickets


def tune(model, parent=None):
    if parent is not None:
        model = PeftModel.from_pretrained(
            model, parent, is_trainable=True, local_files_only=True
        )
    else:
        config = LoraConfig(
            r=8,
            lora_alpha=16,
            lora_dropout=0.0,
            target_modules=["q_proj", "v_proj"],
            task_type="CAUSAL_LM",
            bias="none",
        )
        model = get_peft_model(model, config)
    model.train()
    return model


def batch_for(model, tok, rows, stage):
    return pack([encode(tok, r, stage) for r in rows], tok.pad_token_id, model.device)


@torch.no_grad()
def language_loss(model, tok, split="dev"):
    """逐 token 加权，排除右侧补齐和每段没有前驱的第一个 token。"""
    was_training = model.training
    model.eval()
    total = tokens = 0
    rows = tickets(split)
    for start in range(0, len(rows), 4):
        batch = batch_for(model, tok, rows[start : start + 4], "lm")
        n = int((batch["labels"][:, 1:] != -100).sum())
        total += model(**batch, use_cache=False).loss.item() * n
        tokens += n
    model.train(was_training)
    return total / tokens


def rejected(row, index):
    """只改一个字段，交替构造错类别或错紧急度的反例。"""
    category, priority = row.code
    if index % 2:
        code = category + str(1 - int(priority))
    else:
        code = "BCDA"["ABCD".index(category)] + priority
    return replace(row, code=code)


def pair_scores(model, tok, pair):
    """DPO 使用完整词表计算两个回答的总对数概率，仅累加回答及结束符。"""
    batch = batch_for(model, tok, pair, "sft")
    labels = batch.pop("labels")
    logits = model(**batch, use_cache=False).logits
    losses = F.cross_entropy(
        logits[:, :-1].float().transpose(1, 2), labels[:, 1:], reduction="none"
    )
    return -losses.sum(dim=1)


def dpo_loss(scores, reference, beta=0.1):
    delta = scores - reference.detach()
    return -F.logsigmoid(beta * (delta[0] - delta[1]))


def reinforce_loss(logp, scores):
    weights = logp.new_tensor(advantages(scores))
    return -(weights * logp).mean()


def update(model, tok, stage, *, steps, lr, group, seed, temperature=1.0, notify=None):
    """每个 RL 步骤只用刚采到的一组回答。无奖励差时也跳过 Adam 的动量更新。"""
    if stage not in ("lm", "sft", "dpo", "rl"):
        raise ValueError("训练阶段无效")
    rng = random.Random(seed)
    torch.manual_seed(seed)
    pool = tickets("train")
    batch_size = 2 if stage in ("lm", "sft") else 1
    stream = []
    while len(stream) < steps * batch_size:
        stream.extend(rng.sample(pool, len(pool)))
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=lr, weight_decay=0.0, foreach=False)
    # eval 关闭随机 dropout。它不会关闭梯度，RL 采样和求导仍使用同一策略。
    model.train(stage in ("lm", "sft"))
    if stage == "dpo":
        pairs = [(r, rejected(r, i)) for i, r in enumerate(stream[:steps])]
        with torch.no_grad():
            references = [pair_scores(model, tok, pair) for pair in pairs]
    updates = 0
    trace = []
    for i in range(steps):
        if notify and (i == 0 or i == steps - 1 or (i + 1) % 5 == 0):
            notify(i + 1)
        optimizer.zero_grad(set_to_none=True)
        batch = stream[i * batch_size : (i + 1) * batch_size]
        row = batch[0]
        record = {"step": i + 1}
        if stage == "rl":
            guesses, logp = sample_group(model, tok, row.text, group, temperature)
            scores = [reward(g, row.code) for g in guesses]
            record.update(
                text=row.text,
                target=row.code,
                guesses=guesses,
                scores=scores,
                advantages=advantages(scores),
            )
            if len(set(scores)) == 1:
                record.update(skipped=True, loss=None, grad_norm=0.0)
                trace.append(record)
                del logp
                continue
            loss = reinforce_loss(logp, scores)
        elif stage == "dpo":
            scores = pair_scores(model, tok, pairs[i])
            loss = dpo_loss(scores, references[i])
            record.update(
                chosen=row.code,
                rejected=pairs[i][1].code,
                reference=references[i].tolist(),
                policy=scores.detach().tolist(),
            )
        else:
            data = batch_for(model, tok, batch, stage)
            loss = model(**data, use_cache=False).loss
            record["supervised_tokens"] = int((data["labels"][:, 1:] != -100).sum())
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        optimizer.step()
        updates += 1
        record.update(loss=loss.item(), grad_norm=norm.item())
        trace.append(record)
    return {
        "stage": stage,
        "steps": steps,
        "updates": updates,
        "lr": lr,
        "seed": seed,
        "batch": batch_size,
        "group": group if stage == "rl" else None,
        "temperature": temperature if stage == "rl" else None,
        "trainable": sum(p.numel() for p in params),
        "trace": trace,
    }
