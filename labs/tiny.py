"""可逐行读完的 decoder。字符表和位置编码刻意保持简单，CPU 即可运行。"""

import math
import random
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

VOCAB = "0123456789^=;"
WIDTH, HEADS, LAYERS, LIMIT = 48, 4, 2, 128
PREFIX, ANSWER = 6, 5  # ^4082=  和  4082;
OUT = Path(__file__).resolve().parents[1] / "results"


def init(seed=42):
    torch.manual_seed(seed)
    torch.set_num_threads(1)


def encode(text):
    return [VOCAB.index(c) for c in text]


def decode(ids):
    return "".join(VOCAB[int(i)] for i in ids)


def record(number, reverse=False):
    digits = f"{number:04d}"
    return "^" + digits + "=" + (digits[::-1] if reverse else digits) + ";"


def corpus(seed=42):
    """给输入 ID 去重后再切分。用前 2048 个训练，接下来 256 个验证。"""
    numbers = list(range(10000))
    random.Random(seed).shuffle(numbers)
    train, val = numbers[:2048], numbers[2048:2304]
    assert not set(train) & set(val)
    return train, val


def rows(numbers, reverse=False):
    return torch.tensor([encode(record(n, reverse)) for n in numbers], dtype=torch.long)


def targets(data, answer_only=False):
    x, y = data[:, :-1], data[:, 1:].clone()
    if answer_only:
        # 标签相对输入左移了一格。'=' 所在行就预测答案的第一位。
        y[:, : PREFIX - 1] = -100
    return x, y


def loss(logits, y):
    return F.cross_entropy(logits.flatten(0, 1), y.reshape(-1), ignore_index=-100)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(WIDTH), nn.LayerNorm(WIDTH)
        self.qkv = nn.Linear(WIDTH, 3 * WIDTH, bias=False)
        self.out = nn.Linear(WIDTH, WIDTH, bias=False)
        self.mlp = nn.Sequential(
            nn.Linear(WIDTH, 2 * WIDTH), nn.GELU(), nn.Linear(2 * WIDTH, WIDTH)
        )

    def forward(self, x, past=None):
        b, t, d = x.shape
        q, k, v = self.qkv(self.norm1(x)).chunk(3, dim=-1)
        q, k, v = [z.view(b, t, HEADS, d // HEADS).transpose(1, 2) for z in (q, k, v)]
        if past is not None:
            k = torch.cat((past[0], k), dim=2)
            v = torch.cat((past[1], v), dim=2)
        total = k.size(2)
        # 令新增 query 用绝对位置。单 token 续写时它可以看到整个前缀。
        qi = torch.arange(total - t, total, device=x.device)
        mask = torch.arange(total, device=x.device)[None, :] > qi[:, None]
        scores = q @ k.transpose(-1, -2) / math.sqrt(d // HEADS)
        weights = scores.masked_fill(mask, -torch.inf).softmax(dim=-1)
        attn = (weights @ v).transpose(1, 2).reshape(b, t, d)
        x = x + self.out(attn)
        return x + self.mlp(self.norm2(x)), (k, v)


class TinyLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.token = nn.Embedding(len(VOCAB), WIDTH)
        self.pos = nn.Embedding(LIMIT, WIDTH)
        self.blocks = nn.ModuleList(Block() for _ in range(LAYERS))
        self.norm = nn.LayerNorm(WIDTH)
        self.head = nn.Linear(WIDTH, len(VOCAB), bias=False)

    def forward(self, ids, past=None):
        start = 0 if past is None else past[0][0].size(2)
        end = start + ids.size(1)
        if end > LIMIT:
            raise ValueError(f"输入与缓存合计 {end}，上限 {LIMIT}")
        x = self.token(ids) + self.pos(torch.arange(start, end, device=ids.device))
        cache = []
        for i, layer in enumerate(self.blocks):
            x, kv = layer(x, None if past is None else past[i])
            cache.append(kv)
        return self.head(self.norm(x)), cache


def stream(model, prompt, n=ANSWER, cached=True):
    """调用方用 torch.inference_mode() 包裹整个循环。每次只产出一个新 token。"""
    ids, past = prompt, None
    for _ in range(n):
        step = ids[:, -1:] if cached and past is not None else ids
        logits, past = model(step, past if cached else None)
        token = logits[:, -1].argmax(dim=-1, keepdim=True)
        yield token, logits[:, -1], step.shape[1], past
        ids = torch.cat((ids, token), dim=1)


@torch.inference_mode()
def evaluate(model, data):
    """先 teacher forcing 看损失，再自由生成看整条答案是否正确。"""
    x, y = targets(data)
    logits, _ = model(x)
    pred = torch.cat([s[0] for s in stream(model, data[:, :PREFIX])], dim=1)
    return {
        "all_ce": round(loss(logits, y).item(), 5),
        "answer_ce": round(loss(logits, targets(data, True)[1]).item(), 5),
        "exact": round((pred == data[:, PREFIX:]).all(1).float().mean().item(), 5),
        "example": decode(data[0, :PREFIX]) + decode(pred[0]),
    }


def nbytes(x):
    return x.numel() * x.element_size()
