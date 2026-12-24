"""W10 · 把码值和 scale 分开记账。只有位流需要向上取整。"""


def w10(out_dim: int, in_dim: int, bits: int) -> int:
    """矩阵按位连续打包，每个输出行另有一个 4 B 的 FP32 scale。"""
    if min(out_dim, in_dim, bits) <= 0:
        raise ValueError("维度和位宽都必须为正")
    total_bits = out_dim * in_dim * bits
    packed_bytes = (total_bits + 7) // 8
    scale_bytes = 4 * out_dim
    return packed_bytes + scale_bytes


if __name__ == "__main__":
    for rows, cols in [(3, 5), (5, 3), (1, 15)]:
        print(f"{rows} × {cols}  4 位权重加逐行 scale 共 {w10(rows, cols, 4)} B")
