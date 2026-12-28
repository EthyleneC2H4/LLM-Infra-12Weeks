"""创建专属练习副本并运行小测试。不加载模型，也不改动训练代码。"""

import argparse
import math
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = HERE.parent / "results" / "qwen" / "my_tasks.py"
LIB = HERE / "qwen_practice"
CASES = {
    "1": (
        "greedy",
        [
            (([1, 4, 2, 0], [[4, 0], [0, 1], [2, 3], [1, 0]]), "B1"),
            (([-2, -3, -1, -1], [[2, 3], [1, 0], [5, 5], [0, 4]]), "C0"),
        ],
    ),
    "2": (
        "token_mean",
        [
            (([(2.0, 1), (4.0, 3)],), 3.5),
            (([(1.0, 2), (7.0, 1), (3.0, 1)],), 3.0),
        ],
    ),
    "3": (
        "labels",
        [
            (([9, 8], [33, 16, 151645], 2), [-100, -100, 33, 16, 151645, -100, -100]),
            (([], [17, 18], 0), [17, 18]),
        ],
    ),
    "4": (
        "leave_one_out",
        [
            (([1, 0.5, 0],), [0.75, 0.0, -0.75]),
            (([0.5, 0.5],), [0.0, 0.0]),
            (([1, 1, 1, 0],), [1 / 3, 1 / 3, 1 / 3, -1]),
        ],
    ),
}


def initialize():
    HOME.parent.mkdir(parents=True, exist_ok=True)
    try:
        with HOME.open("xb") as target:
            target.write((LIB / "starter.py").read_bytes())
    except FileExistsError:
        print("已保留原有作答")
    print("练习文件", HOME)


def same(got, want):
    if isinstance(want, list):
        return (
            isinstance(got, list)
            and len(got) == len(want)
            and all(same(x, y) for x, y in zip(got, want, strict=True))
        )
    if isinstance(want, float):
        return type(got) in (float, int) and math.isclose(got, want, abs_tol=1e-7)
    return got == want


def check(number, reference):
    source = LIB / "answers.py" if reference else HOME
    if not source.is_file():
        raise SystemExit("先运行 python3 labs/qwen_work.py init 创建自己的副本")
    name, tests = CASES[number]
    action = runpy.run_path(str(source)).get(name)
    if not callable(action):
        raise SystemExit(f"找不到函数 {name}")
    for i, (args, want) in enumerate(tests, 1):
        try:
            actual = action(*args)
        except NotImplementedError:
            raise SystemExit(f"请先在 {HOME.name} 完成 {name}") from None
        if not same(actual, want):
            raise SystemExit(f"第 {i} 例未通过。输入 {args!r}，期望 {want!r}，实际 {actual!r}")
    print(f"{name} 通过 {len(tests)} 个公开样例")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["init", *CASES])
    parser.add_argument("--reference", action="store_true", help="只检查参考实现")
    args = parser.parse_args()
    if args.task == "init":
        initialize()
    else:
        check(args.task, args.reference)
