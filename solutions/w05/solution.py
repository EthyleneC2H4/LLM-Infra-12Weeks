"""W05 · 用同一页账本记录运算量与理想读写量。"""


def w05(m: int, k: int, n: int, byte_width: int) -> tuple[int, int]:
    """A[m,k] @ B[k,n]。假设读 A、B 各一次，写结果一次。"""
    if min(m, k, n, byte_width) <= 0:
        raise ValueError("矩阵维度和元素宽度都应为正")
    flops = 2 * m * k * n
    reads = m * k + k * n
    writes = m * n
    return flops, (reads + writes) * byte_width


if __name__ == "__main__":
    print(" M   字宽      FLOPs     最少字节    FLOPs/Byte")
    for width in [4, 2]:
        for rows in [1, 8, 32, 128]:
            ops, traffic = w05(rows, 512, 512, width)
            print(f"{rows:3}  {width:3}  {ops:10}  {traffic:10}  {ops / traffic:11.3f}")
