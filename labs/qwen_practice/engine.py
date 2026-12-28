"""同一个聊天模板，三种观察方式。自由生成、受限贪心和按策略采样。"""

import torch
from torch.distributions import Categorical
from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

from .task import RULE, summarize, tickets


def load_base(folder, device, *, full=False):
    # 小批次优先用稳定的 FP32。支持 BF16 的 NVIDIA 卡可用 BF16 存放冻结基座。
    dtype = torch.float32
    if not full and device == "cuda" and torch.cuda.is_bf16_supported():
        dtype = torch.bfloat16
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        folder,
        local_files_only=True,
        trust_remote_code=False,
        use_safetensors=True,
        dtype=dtype,
    )
    return model.to(device).eval(), tok


def prompt_ids(tok, text):
    messages = [{"role": "system", "content": RULE}, {"role": "user", "content": text}]
    return tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)


def encode(tok, row, stage):
    """返回无需监督的前缀和需要监督的后缀。模型内部完成下一词移位。"""
    if stage == "lm":
        return [], tok.encode(row.plain, add_special_tokens=False) + [tok.eos_token_id]
    reply = tok.encode(row.code, add_special_tokens=False) + [tok.eos_token_id]
    return prompt_ids(tok, row.text), reply


def pack(pairs, pad, device):
    """训练时右侧补齐。提示和补齐位置不计损失。"""
    width = max(len(p) + len(y) for p, y in pairs)
    ids, masks, labels = [], [], []
    for prefix, reply in pairs:
        length = len(prefix) + len(reply)
        padding = width - length
        ids.append(prefix + reply + [pad] * padding)
        masks.append([1] * length + [0] * padding)
        labels.append([-100] * len(prefix) + reply + [-100] * padding)
    return {
        name: torch.tensor(rows, device=device)
        for name, rows in [("input_ids", ids), ("attention_mask", masks), ("labels", labels)]
    }


def alphabet(tok, symbols, device):
    """受限解码需要每个候选符号刚好占一枚 token。"""
    parts = [tok.encode(s, add_special_tokens=False) for s in symbols]
    if any(len(p) != 1 for p in parts) or len({p[0] for p in parts}) != len(symbols):
        raise ValueError(f"分词器无法把 {symbols} 编为不同的单个 token")
    return torch.tensor([p[0] for p in parts], device=device)


def next_scores(model, ids, mask, candidates):
    positions = (mask.cumsum(1) - 1).clamp_min(0)
    logits = model(
        input_ids=ids,
        attention_mask=mask,
        position_ids=positions,
        use_cache=False,
        logits_to_keep=1,
    ).logits
    return logits[:, -1].index_select(-1, candidates).float()


def extend(ids, mask, token):
    return torch.cat((ids, token[:, None]), dim=1), torch.cat(
        (mask, torch.ones_like(token[:, None])), dim=1
    )


@torch.inference_mode()
def predict(model, tok, texts):
    """同批次比较两种部署方式。左侧补齐让每行最后一个位置都能预测下一个 token。"""
    model.eval()
    device = model.device
    prompts = [prompt_ids(tok, t) for t in texts]
    width = max(map(len, prompts))
    ids = torch.tensor(
        [[tok.pad_token_id] * (width - len(p)) + p for p in prompts], device=device
    )
    mask = torch.tensor([[0] * (width - len(p)) + [1] * len(p) for p in prompts], device=device)
    config = GenerationConfig(
        do_sample=False,
        max_new_tokens=6,
        use_cache=True,
        bos_token_id=model.config.bos_token_id,
        pad_token_id=tok.pad_token_id,
        eos_token_id=tok.eos_token_id,
    )
    raw = model.generate(input_ids=ids, attention_mask=mask, generation_config=config)[
        :, width:
    ]
    answers = tok.batch_decode(
        raw, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )

    letters = alphabet(tok, "ABCD", device)
    digits = alphabet(tok, "01", device)
    first = next_scores(model, ids, mask, letters).argmax(-1)
    ids, mask = extend(ids, mask, letters[first])
    second = next_scores(model, ids, mask, digits).argmax(-1)
    return [
        {"free": answer, "route": "ABCD"[i] + "01"[j]}
        for answer, i, j in zip(answers, first.tolist(), second.tolist(), strict=True)
    ]


def sample_group(model, tok, text, group, temperature=1.0):
    """从当前策略抽样。第二个符号必须以实际抽到的第一个符号为条件。"""
    device = model.device
    ids = torch.tensor([prompt_ids(tok, text)], device=device)
    mask = torch.ones_like(ids)
    letters = alphabet(tok, "ABCD", device)
    digits = alphabet(tok, "01", device)
    p = Categorical(logits=next_scores(model, ids, mask, letters)[0] / temperature)
    first = p.sample((group,))
    ids, mask = extend(ids.expand(group, -1), mask.expand(group, -1), letters[first])
    q = Categorical(logits=next_scores(model, ids, mask, digits) / temperature)
    second = q.sample()
    # 离散采样本身不反传，保留产生这条动作的两项 log 概率的计算图。
    logp = p.log_prob(first) + q.log_prob(second)
    guesses = [
        "ABCD"[i] + "01"[j] for i, j in zip(first.tolist(), second.tolist(), strict=True)
    ]
    return guesses, logp


def evaluate(model, tok, split="dev", batch_size=4):
    cases = tickets(split)
    rows = []
    for start in range(0, len(cases), batch_size):
        batch = cases[start : start + batch_size]
        preds = predict(model, tok, [r.text for r in batch])
        for item, pred in zip(batch, preds, strict=True):
            rows.append({"text": item.text, "target": item.code, **pred})
    return {"metrics": summarize(rows), "rows": rows}


@torch.inference_mode()
def cache_probe(model, tok, text):
    """把最后一枚输入先拿走，复用前缀缓存送回，再与全量前向比较。"""
    model.eval()
    ids = torch.tensor([prompt_ids(tok, text)], device=model.device)
    full = model(ids, use_cache=False, logits_to_keep=1).logits[0, -1].float()
    prefix = model(ids[:, :-1], use_cache=True, logits_to_keep=1)
    cache = prefix.past_key_values
    before = cache.get_seq_length()
    step = model(ids[:, -1:], past_key_values=cache, use_cache=True, logits_to_keep=1)
    last = step.logits[0, -1].float()
    after = step.past_key_values.get_seq_length()
    tensor_bytes = sum(
        t.numel() * t.element_size()
        for key, value in step.past_key_values
        for t in (key, value)
    )
    return {
        "before": before,
        "after": after,
        "bytes_per_token": tensor_bytes // after,
        "same_top1": bool(last.argmax() == full.argmax()),
        "max_abs_logit_delta": (last - full).abs().max().item(),
    }
