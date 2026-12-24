"""W01 · 同一条文本，向左右各借一个切片。"""


def w01(ids: list[int]) -> tuple[list[int], list[int]]:
    """位置 i 的输入用来预测位置 i+1，末尾没有下一个目标。"""
    if len(ids) < 2:
        raise ValueError("至少需要两个 token 才能构成一对输入和目标")
    return ids[:-1], ids[1:]


if __name__ == "__main__":
    vocab = "0123456789^=;"
    text = "^0017=0017;"
    inputs, targets = w01([vocab.index(char) for char in text])
    print("输入", " ".join(vocab[i] for i in inputs))
    print("目标", " ".join(vocab[i] for i in targets))
    print("等号后预测的第一位", vocab[targets[text.index("=")]])
    print("最短样本", w01([8, 0]))
