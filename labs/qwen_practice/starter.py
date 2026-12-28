"""Qwen 手写练习。请在 results/qwen/my_tasks.py 副本作答，只用标准库。"""


def greedy(category_scores, priority_by_category):
    """1. 先选 A–D 中分数最大的类别，再查该类别对应的 0/1 分数。平分取前者。"""
    raise NotImplementedError


def token_mean(batches):
    """2. 输入是若干 (平均损失, 有效 token 数)。按 token 数合并，计数和为正。"""
    raise NotImplementedError


def labels(prefix, reply, padding):
    """3. 返回与输入同长的标签。reply 已含结束符，提示与末尾补齐标为 -100。"""
    raise NotImplementedError


def leave_one_out(rewards):
    """4. 至少两个候选。每项奖励减去其余候选的均值，返回优势列表。"""
    raise NotImplementedError
