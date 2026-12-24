"""从公开测试复核自己的函数。未完成的题给出提示，不替你填写答案。"""

import argparse
import math
import sys
from pathlib import Path
from runpy import run_path

import torch

HINTS = [
    "同一行里的 y 比 x 晚一格。试试两个元素的边界。",
    "先清上一次梯度。测例会连续更新两次，用默认 mean 交叉熵。",
    "去重发生在切分之前，并且要稳定保序。",
    "标签先左移，再问哪个位置预测回答第一位。别修改原始列表。",
    "A 和 B 各读一遍，C 写一遍，结果矩阵也要算流量。",
    "让每行最大值归零。保留行维度，不要跨行归一化。",
    "每个均值先乘各自有效 token 数。某个 rank 可以是 0。",
    "第二层的每块对所有输出维度都有贡献。检查分块的轴。",
    "K、V 两份，使用 KV 头数。别把多个请求补到最大长度。",
    "把 payload 位数换成字节，另加每行 4 字节。",
    "每个请求先分别向上取整，共享部分向下取整，只扣一次。",
    "先过滤 None，首 token 后共有 n−1 段。只用最后一个 token 的时间。",
]


def close(a, b):
    if isinstance(b, torch.Tensor):
        torch.testing.assert_close(a, b, rtol=1e-5, atol=1e-6)
    elif isinstance(b, (tuple, list)):
        assert type(a) is type(b) and len(a) == len(b), f"得到 {a!r}，期望 {b!r}"
        for v, exp in zip(a, b):
            close(v, exp)
    elif isinstance(b, float):
        assert math.isclose(a, b, abs_tol=1e-6, rel_tol=1e-5), f"得到 {a}，期望 {b}"
    else:
        assert a == b, f"得到 {a!r}，期望 {b!r}"


def invalid(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError("预期得到 ValueError")


def test(w, f):
    torch.manual_seed(17)
    if w == 1:
        close(f([9, 3, 4, 1]), ([9, 3, 4], [3, 4, 1]))
        close(f([2, 0]), ([2], [0]))
    elif w == 2:
        from copy import deepcopy

        model = torch.nn.Linear(3, 4)
        ref = deepcopy(model)
        a, b = (torch.optim.SGD(net.parameters(), lr=0.25) for net in [model, ref])
        for _ in range(2):
            x = torch.randn(5, 3)
            y = torch.tensor([1, 0, 1, 2, 3])
            b.zero_grad()
            ce = torch.nn.functional.cross_entropy(ref(x), y)
            ce.backward()
            b.step()
            actual = f(model, a, x, y)
            assert isinstance(actual, float), "请返回 Python float"
            close(actual, ce.item())
            for p, q in zip(model.parameters(), ref.parameters()):
                close(p, q)
    elif w == 3:
        close(f(["a", "c", "a", "b", "a", "d", "c"], 2), (["a", "c"], ["b", "d"]))
        close(f(["z", "z"], 0), ([], ["z"]))
    elif w == 4:
        ids = [1, 9, 3, 8, 0, 2]
        close(f(ids, 3), [-100, -100, 8, 0, 2])
        close(ids, [1, 9, 3, 8, 0, 2])
        close(f([4, 5], 1), [5])
    elif w == 5:
        close(f(1, 512, 512, 4), (524288, 1052672))
        close(f(3, 7, 2, 2), (84, 82))
    elif w == 6:
        for x in [
            torch.randn(3, 4),
            torch.tensor([[1000.0, 1001.0], [-9999.0, -9999.0]]),
            torch.randn(2, 1),
        ]:
            close(f(x.clone()), torch.softmax(x, dim=1))
    elif w == 7:
        close(f([1.0, 3.0], [2, 6]), 2.5)
        close(f([1.0, 7.0, 0.0], [3, 1, 0]), 2.5)
        invalid(f, [0.0, 0.0], [0, 0])
    elif w == 8:
        for p in [1, 2, 4]:
            x, a, b = torch.randn(7, 5), torch.randn(5, 12), torch.randn(12, 3)
            close(f(x, a, b, p), torch.nn.functional.gelu(x @ a) @ b)
    elif w == 9:
        close(f(24, 2, 64, 2, [4096]), 50331648)
        close(f(2, 4, 12, 4, [6, 10, 4]), 15360)
        close(f(1, 1, 4, 2, []), 0)
    elif w == 10:
        close(f(3, 5, 4), 20)
        close(f(8, 4, 8), 64)
    elif w == 11:
        close(f(14, 14, 10, 4), 6)
        close(f(8, 16, 8, 8), 2)
        close(f(1, 1, 1, 4), 2)
    elif w == 12:
        close(f(1, [(2, None), (4, 0), (8, 7), (14, 2), (27, None)]), (3.0, 5.0))
        close(f(0, [(3, 0)]), (3.0, None))
        invalid(f, 1, [(3, None)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("week", help="周数 1–12 或 all")
    ap.add_argument(
        "--reference", action="store_true", help="按同样标准检查 solutions/ 中的参考实现"
    )
    args = ap.parse_args()
    if not __debug__:
        ap.error("自测需要开启断言，请移除 -O 或 PYTHONOPTIMIZE")
    if args.week != "all" and (not args.week.isdigit() or not 1 <= int(args.week) <= 12):
        ap.error("请传入周数 1–12 或 all")
    root = Path(__file__).resolve().parents[1]
    print("本次检查参考实现" if args.reference else "本次检查你的 labs/my_lab.py")
    work = {} if args.reference else run_path(str(root / "labs" / "my_lab.py"))
    tested = list(range(1, 13)) if args.week == "all" else [int(args.week)]
    ok = 0
    for w in tested:
        name = f"w{w:02}"
        if args.reference:
            file = root / "solutions" / name / "solution.py"
            work = run_path(str(file))
        fn = work[name]
        try:
            test(w, fn)
        except NotImplementedError:
            print(
                f"{name} 尚未动笔，打开 labs/my_lab.py 找同名函数。\n{fn.__doc__}\n提示　{HINTS[w - 1]}"
            )
        except (
            AssertionError,
            RuntimeError,
            ValueError,
            TypeError,
            ArithmeticError,
            IndexError,
            AttributeError,
            KeyError,
        ) as exc:
            print(f"{name} 待修改 · {type(exc).__name__} {exc}\n提示　{HINTS[w - 1]}")
        else:
            ok += 1
            print(f"{name} 通过公开样例")
    print(f"本次通过 {ok}/{len(tested)}")
    return int(ok != len(tested))


if __name__ == "__main__":
    sys.exit(main())
