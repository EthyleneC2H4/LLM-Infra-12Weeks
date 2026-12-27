"""在本机的 DeepInfer 源码中定位一次请求经过的调用点，不导入或运行上游代码。"""

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = "deepinfer/entrypoints/llm.py"
ENGINE = "deepinfer/engine/llm_engine.py"
WORKER = "deepinfer/worker/worker.py"

# 按阅读顺序选取调用点，并非逐条执行的运行时跟踪。
ROUTE = [
    ("提交提示", "examples/offline_inference.py", "main", "llm.generate"),
    ("拆成请求", ENTRY, "LLM.generate", "self._add_request"),
    ("交给引擎", ENTRY, "LLM._add_request", "self.llm_engine.add_request"),
    ("排入序列", ENGINE, "LLMEngine.add_request", "self.scheduler.add_sequence"),
    ("驱动循环", ENTRY, "LLM._run_engine", "self.llm_engine.step"),
    ("选出批次", ENGINE, "LLMEngine.step", "self.scheduler.schedule"),
    ("发起执行", ENGINE, "LLMEngine._execute_model_async_step", "self._run_workers"),
    ("运行前向", WORKER, "Worker.execute_model_step", "self.model_runner.execute_main_model"),
    ("处理上一步", WORKER, "Worker.execute_model_step", "self._post_process_step"),
    ("发起本步采样", WORKER, "Worker.execute_model_step", "self.model_runner.execute_sample"),
    ("排空在途输出", ENTRY, "LLM._run_engine", "self.llm_engine.flush_inflight_reqs"),
    ("保留输出副本", ENTRY, "LLM._run_engine", "RequestOutput.clone"),
]


def locate(path, owner, target):
    """给出指定方法中第一次真实调用的行号，忽略注释和字符串。"""
    scope = ast.parse(path.read_text(encoding="utf-8"))
    for name in owner.split("."):
        scope = next(
            (
                node
                for node in scope.body
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == name
            ),
            None,
        )
        if scope is None:
            raise ValueError(f"找不到 {owner}，请检查上游版本")
    calls = [
        node.lineno
        for node in ast.walk(scope)
        if isinstance(node, ast.Call) and ast.unparse(node.func) == target
    ]
    if not calls:
        raise ValueError(f"{owner} 里找不到 {target}，请检查调用是否改名")
    return min(calls)


def trace(repo):
    if not (repo / "examples/offline_inference.py").is_file():
        raise ValueError(
            "缺少 DeepInfer 源码。请看 DeepInfer.md 的源码准备，或用 --repo 指定源码根目录。"
        )
    return [
        {
            "stage": stage,
            "file": file,
            "function": owner,
            "call": call,
            "line": locate(repo / file, owner, call),
        }
        for stage, file, owner, call in ROUTE
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        type=Path,
        default=ROOT / "upstream" / "DeepInfer",
        help="官方 DeepInfer 仓库根目录",
    )
    try:
        print(json.dumps(trace(parser.parse_args().repo), indent=2, ensure_ascii=False))
    except (OSError, SyntaxError, ValueError) as exc:
        parser.error(str(exc))
