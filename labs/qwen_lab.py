"""本机 Qwen 实验。只有 fetch 访问模型站点，结果写入 results/qwen/<实验名>/。"""

import argparse
import importlib.util
import json
import math
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from qwen_practice import reports, service, task, weights

STAGES = ("base", "lm", "sft", "dpo", "rl", "full")
DEFAULTS = {
    "lm": (6, 1e-4),
    "sft": (24, 4e-4),
    "dpo": (8, 6e-5),
    "rl": (12, 8e-5),
    "full": (4, 1e-5),
}
EXAMPLE = "快递到哪了，明早出差，现在急需。"


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    actions = {
        "check": "检查数据与本地环境，不下载",
        "fetch": "下载并校验官方权重和分词文件",
        "infer": "对同一条工单做两种贪心解码",
        "cache": "比较完整前向和增量前向，统计缓存张量的字节数",
        "base": "记录原模型在开发集的基线",
        "lm": "在未标注工单上做 LoRA 继续训练",
        "sft": "只监督回复，训练新的 LoRA 适配器",
        "dpo": "从 SFT 出发，使用固定的偏好对",
        "rl": "从 SFT 出发，在线采样并按可验证奖励更新",
        "full": "选做，单张 CUDA 卡上全参数继续训练",
        "evaluate": "从磁盘重载一个阶段，重测开发集或最终验收",
        "compare": "核对多个阶段保存的同一划分报告",
        "serve": "启动本地 HTTP 服务，--smoke 可自测后退出",
        "ask": "向正在运行的本机服务发送一条工单",
    }
    for name, help_text in actions.items():
        sub = commands.add_parser(name, help=help_text, description=help_text)
        if name not in ("ask", "compare"):
            sub.add_argument(
                "--model", type=Path, default=weights.DEFAULT_MODEL, help="本地官方模型目录"
            )
        if name == "fetch":
            sub.add_argument("--source", choices=weights.SOURCES, default="modelscope")
        if name not in ("check", "fetch", "ask"):
            sub.add_argument("--run", default="first", help="实验名，如 first 或 trial2")
            sub.add_argument(
                "--output", type=Path, default=weights.ROOT / "results/qwen", help="实验根目录"
            )
            if name != "compare":
                sub.add_argument(
                    "--device", choices=["auto", "cpu", "cuda", "mps"], default="auto"
                )
        if name in DEFAULTS:
            steps, lr = DEFAULTS[name]
            sub.add_argument("--steps", type=int, default=steps, help=f"尝试步数，默认 {steps}")
            sub.add_argument("--lr", type=float, default=lr, help=f"学习率，默认 {lr}")
            sub.add_argument("--seed", type=int, default=7)
        if name == "rl":
            sub.add_argument("--group", type=int, default=6, help="每条工单采样数，默认 6")
            sub.add_argument(
                "--temperature", type=float, default=1.0, help="两步采样的温度，默认 1.0"
            )
        if name in ("rl", "dpo"):
            sub.add_argument("--from-run", help="读取这轮的 SFT 适配器，默认与 --run 相同")
        if name in ("infer", "cache", "serve", "evaluate"):
            sub.add_argument("--stage", choices=STAGES, default="base")
        if name in ("infer", "cache", "serve", "ask"):
            sub.add_argument("--text", default=EXAMPLE)
        if name in ("serve", "ask"):
            sub.add_argument("--port", type=int, default=8765)
        if name == "serve":
            sub.add_argument("--smoke", action="store_true", help="临时端口收发一次并退出")
        if name in ("compare", "evaluate"):
            sub.add_argument("--split", choices=("dev", "test"), default="dev")
        if name == "compare":
            sub.add_argument(
                "--stages", choices=STAGES, nargs="+", default=["base", "sft", "rl"]
            )
    return parser


def validate(a):
    for option in ("run", "from_run"):
        value = getattr(a, option, None)
        if value is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", value):
            raise ValueError("--run 与 --from-run 只使用英文字母、数字、下划线或短横线")
    if hasattr(a, "temperature") and not 0 < a.temperature <= 10:
        raise ValueError("--temperature 须大于 0，本练习上限为 10")
    if getattr(a, "steps", 1) < 1:
        raise ValueError("--steps 至少为 1")
    if not 2 <= getattr(a, "group", 2) <= 32:
        raise ValueError("--group 需在 2–32 之间，至少两个样本才能互当基线")
    if hasattr(a, "lr") and not (math.isfinite(a.lr) and a.lr > 0):
        raise ValueError("--lr 需为有限的正数")
    if not 1 <= getattr(a, "port", 8765) <= 65535:
        raise ValueError("--port 必须在 1–65535 之间")
    if hasattr(a, "text") and (not a.text.strip() or len(a.text) > 512):
        raise ValueError("--text 需为 1–512 个字符")


def source_run(a):
    return a.output / (getattr(a, "from_run", None) or a.run)


def preflight(a, root):
    """先找依赖和重复的目录，避免加载大文件以后才发现步骤没做完。"""
    if a.action in STAGES and (root / a.action).exists():
        raise ValueError(
            f"{a.action} 已存在。用 evaluate --stage {a.action} 复测，或换 --run 名称重新做"
        )
    stage = "sft" if a.action in ("rl", "dpo") else getattr(a, "stage", "base")
    if stage != "base":
        parent = source_run(a)
        meta = reports.read(parent / stage / "report.json")
        if meta.get("stage") != stage or meta.get("task") != task.fingerprint("dev"):
            raise ValueError(f"{stage.upper()} 报告与本轮任务不一致，请重新核对 --run")
        expected = (
            "model/model.safetensors"
            if stage == "full"
            else "adapter/adapter_model.safetensors"
        )
        if not (parent / stage / expected).is_file():
            raise ValueError(f"缺少 {stage}/{expected}，请复制完整阶段目录")
    if a.action == "evaluate" and a.split == "test":
        if (root / stage / "test.json").exists():
            raise ValueError("该版本已经做过最终验收，请直接用 compare --split test 查看")
        if not (root / stage / "report.json").is_file():
            raise ValueError("先在同一 --run 下保存开发集基线")


def load_stage(model, root, stage):
    if stage in ("base", "full"):
        return model
    from peft import PeftModel

    return PeftModel.from_pretrained(
        model, root / stage / "adapter", is_trainable=False, local_files_only=True
    ).eval()


def experiment(a, root, model, tok):
    import torch
    from qwen_practice import engine, train

    stage = a.action
    dest = root / stage
    parent = "sft" if stage in ("dpo", "rl") else "base"
    result = {
        "stage": stage,
        "run": a.run,
        "model": weights.MODEL,
        "task": task.fingerprint("dev"),
        "split": "dev",
        "device": model.device.type,
        "dtype": str(model.dtype),
    }
    if stage != "base":
        torch.manual_seed(a.seed)
        if stage == "full":
            if model.device.type != "cuda":
                raise ValueError("全参数选做分支需要 CUDA。普通本机请用 lm")
        elif parent == "sft":
            model = train.tune(model, source_run(a) / parent / "adapter")
        else:
            model = train.tune(model)
        if stage in ("lm", "full"):
            result["dev_nll_before"] = train.language_loss(model, tok)
        if model.device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        training = train.update(
            model,
            tok,
            "lm" if stage == "full" else stage,
            steps=a.steps,
            lr=a.lr,
            group=getattr(a, "group", 0),
            temperature=getattr(a, "temperature", 1.0),
            seed=a.seed,
            notify=lambda i: print(
                f"{stage} · 训练第 {i}/{a.steps} 步", file=sys.stderr, flush=True
            ),
        )
        training.update(
            parent=parent, stage=stage, seconds=round(time.perf_counter() - start, 3)
        )
        if parent == "sft":
            training["source_run"] = source_run(a).name
        if model.device.type == "cuda":
            training["peak_allocated_mib"] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
        result["train"] = training
        if stage in ("lm", "full"):
            result["dev_nll_after"] = train.language_loss(model, tok)
    print("正在比较 16 条开发工单的自由生成和受限路由…", file=sys.stderr, flush=True)
    result.update(engine.evaluate(model, tok))
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        folder = Path(scratch)
        if stage == "full":
            model.save_pretrained(folder / "model", safe_serialization=True)
            tok.save_pretrained(folder / "model")
        elif stage != "base":
            model.peft_config["default"].base_model_name_or_path = weights.MODEL
            model.save_pretrained(
                folder / "adapter", safe_serialization=True, save_embedding_layers=False
            )
        reports.write(folder / "report.json", result)
        folder.rename(dest)
    return result


def run(a):
    validate(a)
    if a.action == "check":
        return {
            "model": weights.MODEL,
            "samples": {k: len(task.tickets(k)) for k in task.SPLITS},
            "missing_files": weights.missing_files(a.model),
            "missing_packages": [
                p
                for p in ("torch", "transformers", "peft", "accelerate")
                if not importlib.util.find_spec(p)
            ],
            "example": vars(task.tickets("train")[0]),
            "advantages": task.advantages([1, 0.5, 0]),
        }
    if a.action == "fetch":
        return weights.fetch(a.model, a.source)
    if a.action == "ask":
        return service.request(a.port, a.text)
    root = a.output / a.run
    if a.action == "compare":
        return reports.compare(root, a.stages, a.split)

    preflight(a, root)
    print("正在核对本地模型文件…", file=sys.stderr, flush=True)
    weights.require_model(a.model)
    os.environ.update(
        USE_TF="0", USE_FLAX="0", HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false"
    )
    import torch
    from qwen_practice import engine

    device = (
        a.device if a.device != "auto" else ("cuda" if torch.cuda.is_available() else "cpu")
    )
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA 不可用，请检查驱动和 PyTorch 或选择 --device cpu")
    if device == "mps" and not torch.backends.mps.is_available():
        raise ValueError("MPS 不可用，请选择 --device cpu")
    if a.action == "full" and device != "cuda":
        raise ValueError("full 是单卡选做分支。普通本机请用 lm")
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    print(f"正在加载模型 · {device}", file=sys.stderr, flush=True)
    reload_full = getattr(a, "stage", None) == "full"
    folder = root / "full/model" if reload_full else a.model
    model, tok = engine.load_base(folder, device, full=reload_full or a.action == "full")
    if a.action in STAGES:
        result = experiment(a, root, model, tok)
        print("已保存", root / a.action / "report.json")
        output = {k: v for k, v in result.items() if k not in ("task", "rows", "train")}
        if "train" in result:
            output["train"] = {k: v for k, v in result["train"].items() if k != "trace"}
        return output

    model = load_stage(model, root, a.stage)
    if a.action == "infer":
        return {"stage": a.stage, "text": a.text, **engine.predict(model, tok, [a.text])[0]}
    if a.action == "cache":
        return engine.cache_probe(model, tok, a.text)
    if a.action == "serve":
        return service.serve(model, tok, a.stage, a.port, a.smoke, a.text)
    data = engine.evaluate(model, tok, a.split)
    if a.split == "test":
        reports.write(
            root / a.stage / "test.json",
            {
                "stage": a.stage,
                "split": "test",
                "task": task.fingerprint("test"),
                "model": weights.MODEL,
                **data,
            },
        )
    return {"stage": a.stage, "split": a.split, **data["metrics"]}


if __name__ == "__main__":
    parser = options()
    try:
        result = run(parser.parse_args())
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))
