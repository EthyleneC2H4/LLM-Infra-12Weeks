"""W03 · 相同 ID 先合并，再切训练集和验证集。"""


def w03(records: list[str], n_train: int) -> tuple[list[str], list[str]]:
    """只处理精确重复。字典按首次插入顺序保留键。"""
    if n_train < 0:
        raise ValueError("训练集条数不能是负数")
    unique = list(dict.fromkeys(records))
    return unique[:n_train], unique[n_train:]


if __name__ == "__main__":
    data = ["A", "B", "A", "C", "B", "D"]
    print("先切分会泄漏", sorted(set(data[:2]) & set(data[2:])))
    train, valid = w03(data, n_train=2)
    print("训练集", train, "验证集", valid)
    print("共同 ID", sorted(set(train) & set(valid)))
