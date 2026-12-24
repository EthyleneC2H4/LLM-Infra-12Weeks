"""只改这个文件即可做每周独立题。可用 Python 标准库或 PyTorch。
每个函数替换对应的 raise 行。每周运行 python3 labs/check.py 周数。
"""

import math  # noqa: F401

import torch  # noqa: F401


def w01(ids):
    """给定长度至少为 2 的整数列表，返回等长的下一词预测输入列表和标签列表 (x, y)。"""
    raise NotImplementedError


def w02(net, opt, x, y):
    """分类模型完成一次更新。先清梯度，前向、平均交叉熵、反向、step。返回更新前的 loss 浮点数。"""
    raise NotImplementedError


def w03(records, n_train):
    """列表含重复的字符串 ID。保留首次出现的顺序，去重后取前 n_train 条，其余验证。返回两列表。"""
    raise NotImplementedError


def w04(ids, prompt_len):
    """未移位的整条样本含 prompt 和回答。返回已左移的标签列表，屏蔽所有提示目标为 -100。"""
    raise NotImplementedError


def w05(m, k, n, byte_width):
    """理想 matmul A[m,k] @ B[k,n]。返回 (FLOPs, 最少读写字节)，每次乘加按 2 FLOPs 算。"""
    raise NotImplementedError


def w06(scores):
    """输入二维浮点张量，逐行实现数值稳定 softmax。练习时只用 max、exp、sum 和算术。"""
    raise NotImplementedError


def w07(local_means, token_counts):
    """各 rank 的 token 平均损失和有效 token 数。返回全局 token 均值。总数为零时抛 ValueError。"""
    raise NotImplementedError


def w08(x, w1, w2, parts):
    """X @ W1 → GELU → @ W2。W1 按列、W2 按行分成 parts 片，合并局部输出，返回张量。"""
    raise NotImplementedError


def w09(layers, kv_heads, head_dim, elem_bytes, lengths):
    """无共享、无页内空洞的常规 KV，lengths 是每请求当前已缓存长度。返回整数总字节数。"""
    raise NotImplementedError


def w10(out_dim, in_dim, bits):
    """假设矩阵连续按 bit 打包，每个输出行一个 FP32 scale，无其他开销。返回总字节数，向上取整。"""
    raise NotImplementedError


def w11(length_a, length_b, common, block):
    """两个提示的 KV 块数。仅完整共同前缀块能共享，尾块按各自长度向上取整。返回物理块总数。"""
    raise NotImplementedError


def w12(sent_ms, events):
    """events 为 (毫秒时间戳, token_id 或 None) 的有序列表，每条有效事件一个 token。
    返回 (TTFT, TPOT)，只有一枚时 TPOT 为 None。没有有效 token 时抛 ValueError。0 是有效 ID。
    """
    raise NotImplementedError
