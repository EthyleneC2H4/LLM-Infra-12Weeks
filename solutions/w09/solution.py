"""W09 · KV 容量只按已经写入的 token 和实际的 KV 头数计算。"""


def w09(layers: int, kv_heads: int, head_dim: int, elem_bytes: int, lengths: list[int]) -> int:
    """常规 MHA/GQA，无前缀共享、无分页空洞，所有层头数相同。"""
    if min(layers, kv_heads, head_dim, elem_bytes) <= 0:
        raise ValueError("层数、KV 头数、头宽和元素字节数都要为正")
    if any(length < 0 for length in lengths):
        raise ValueError("驻留长度不能为负数")
    bytes_per_token = 2 * layers * kv_heads * head_dim * elem_bytes
    return bytes_per_token * sum(lengths)


if __name__ == "__main__":
    for step in range(1, 6):
        cached = 6 + step - 1
        print(f"第 {step} 次前向    缓存 {cached:2} 个位置    {w09(2, 4, 12, 4, [cached])} B")
    batch = [128, 512, 1024, 2048]
    print("四条请求合计", w09(24, 2, 64, 2, batch) / 2**20, "MiB")
