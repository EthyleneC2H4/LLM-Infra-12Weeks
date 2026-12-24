"""W11 · 私有尾块向上取整，能共享的整块向下取整。"""


def w11(length_a: int, length_b: int, common: int, block: int) -> int:
    """两个提示同时驻留，只有完整的相同前缀块可以共享。"""
    if block <= 0 or not 0 <= common <= min(length_a, length_b):
        raise ValueError("块长须为正，共同前缀不能超过任一提示的长度")

    blocks_a = (length_a + block - 1) // block
    blocks_b = (length_b + block - 1) // block
    shared = common // block
    return blocks_a + blocks_b - shared


if __name__ == "__main__":
    print("每条 14 个 token，块长 4")
    for prefix in [0, 3, 4, 7, 8, 10, 14]:
        print(f"共同前缀 {prefix:2}   实际占 {w11(14, 14, prefix, 4)} 块")
