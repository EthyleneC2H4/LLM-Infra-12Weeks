"""W04 · 只监督回答，再用一个确定的规则给生成结果打分。"""


def w04(ids: list[int], prompt_len: int) -> list[int]:
    """返回已经移位的标签，配合 inputs = ids[:-1]。"""
    if not 1 <= prompt_len <= len(ids):
        raise ValueError("提示至少有一个 token，且不能长于整条样本")
    # 提示的最后一个位置已经在预测回答的第一位。
    ignored = [-100] * (prompt_len - 1)
    return ignored + ids[prompt_len:]


def correct_reverse(prompt: str, answer: str) -> bool:
    """严格匹配四位 ASCII 数字和结束符，保留前导零。"""
    if len(prompt) != 6 or prompt[0] != "^" or prompt[-1] != "=":
        return False
    digits = prompt[1:-1]
    if not digits.isascii() or not digits.isdigit():
        return False
    return answer == digits[::-1] + ";"


if __name__ == "__main__":
    vocab = "0123456789^=;"
    ids = [vocab.index(c) for c in "^4082=2804;"]
    print("监督标签", w04(ids, prompt_len=6))
    for candidate in ["2804;", "4082;", "2804"]:
        print(candidate, "得分", int(correct_reverse("^4082=", candidate)))
