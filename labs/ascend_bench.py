"""让 EvalScope 实际测到本机 Qwen 的流式输出。只暴露随机回环端口，测完即关闭。"""

import argparse
import json
import os
import shutil
import subprocess
import threading
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import mean
from tempfile import mkdtemp
from time import perf_counter, time

from qwen_practice.weights import DEFAULT_MODEL, require_model

PROMPT = "Continue the list using digits only: 1 2 3 4 5"
MODEL = "qwen-lab"
ROOT = Path(__file__).resolve().parents[1]


def handler(model, tokenizer, trace):
    import torch

    # 刻意只用一个工作线程执行模型，第二个请求可能排队。这里没有连续批处理。
    gate = threading.Lock()

    class Chat(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def emit(self, data):
            payload = (
                json.dumps(data, ensure_ascii=False) if isinstance(data, dict) else data
            )
            self.wfile.write(f"data: {payload}\n\n".encode())
            self.wfile.flush()

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                return self.send_error(404)
            try:
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= 8192:
                    raise ValueError
                body = json.loads(self.rfile.read(n))
                messages = body["messages"]
                if not body.get("stream") or messages[-1]["content"] != PROMPT:
                    raise ValueError
            except (KeyError, TypeError, IndexError, ValueError):
                return self.send_error(
                    400, "Only the built-in streaming exercise is supported"
                )
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            meta = {
                "id": f"chatcmpl-{self.client_address[1]}",
                "object": "chat.completion.chunk",
                "created": int(time()),
                "model": MODEL,
            }

            def emit_delta(delta, finish=None):
                self.emit(
                    {
                        **meta,
                        "choices": [
                            {"index": 0, "delta": delta, "finish_reason": finish}
                        ],
                    }
                )

            queued = perf_counter()
            with gate, torch.inference_mode():
                acquired = perf_counter()
                if model.device.type == "npu":
                    torch.npu.set_device(model.device)
                first = None
                ids = tokenizer.apply_chat_template(
                    [{"role": "user", "content": PROMPT}],
                    tokenize=True,
                    add_generation_prompt=True,
                )
                step = torch.tensor([ids], device=model.device)
                cache = None
                emit_delta({"role": "assistant"})
                count = 0
                reason = "length"
                for _ in range(8):
                    out = model(
                        step, past_key_values=cache, use_cache=True, logits_to_keep=1
                    )
                    cache = out.past_key_values
                    step = out.logits[:, -1].argmax(-1, keepdim=True)
                    token = int(step.item())
                    if token == tokenizer.eos_token_id:
                        reason = "stop"
                        break
                    if first is None:
                        first = perf_counter()
                    count += 1
                    emit_delta({"content": tokenizer.decode([token])})
                emit_delta({}, reason)
                self.emit(
                    {
                        **meta,
                        "choices": [],
                        "usage": {
                            "prompt_tokens": len(ids),
                            "completion_tokens": count,
                            "total_tokens": len(ids) + count,
                        },
                    }
                )
                trace.append(
                    {
                        "tokens": count,
                        "wait_ms": round((acquired - queued) * 1000, 3),
                        "first_work_ms": round((first - acquired) * 1000, 3)
                        if first
                        else None,
                    }
                )
                self.emit("[DONE]")

    return Chat


def warmup(port):
    # 同步读完整个预热请求，不能让它和正式测量争抢同一把锁。
    conn = HTTPConnection("127.0.0.1", port, timeout=90)
    payload = {"messages": [{"role": "user", "content": PROMPT}], "stream": True}
    try:
        conn.request("POST", "/v1/chat/completions", body=json.dumps(payload))
        res = conn.getresponse()
        if res.status != 200 or b"[DONE]" not in res.read():
            raise RuntimeError("预热请求未完整结束")
    finally:
        conn.close()


def summary(run_dir, trace, number):
    found = list(run_dir.rglob("benchmark_summary.json"))
    if len(found) != 1 or len(trace) != number:
        raise ValueError("请求计数与结果文件不符，暂不做性能判断。")
    raw = json.loads(found[0].read_text(encoding="utf-8"))
    if raw["Success Requests"] != number or any(not row["tokens"] for row in trace):
        raise ValueError("请先核对失败请求或空输出")
    fields = (
        "Concurrency",
        "Total Requests",
        "Success Requests",
        "Failed Requests",
        "Avg Input Tokens",
        "Avg Output Tokens",
        "Avg TTFT (ms)",
        "Avg TPOT (ms)",
        "Output Throughput (tok/s)",
    )
    return {
        **{field: raw[field] for field in fields},
        "mean_wait_ms": round(mean(t["wait_ms"] for t in trace), 3),
        "mean_first_work_ms": round(mean(t["first_work_ms"] for t in trace), 3),
        "server_trace": list(trace),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evalscope", default="evalscope", help="独立压测环境中的 evalscope 可执行文件"
    )
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--device", choices=("cpu", "npu"), default="cpu")
    parser.add_argument(
        "--number", type=int, default=6, help="每组请求数，默认只跑通链路"
    )
    args = parser.parse_args()
    binary = shutil.which(args.evalscope)
    if not binary:
        parser.error(
            "未找到 EvalScope。请按专题说明单独安装，用 --evalscope 指定可执行文件。"
        )
    if args.number < 2:
        parser.error("每组至少两条请求")
    require_model(args.model)
    import torch
    from qwen_practice.engine import load_base

    if args.device == "npu":
        from ascend_device import select_npu

        select_npu(0)
    torch.set_num_threads(4)
    model, tok = load_base(args.model, args.device, full=True)
    env = {
        **os.environ,
        "NO_PROXY": "127.0.0.1,localhost,::1",
        "no_proxy": "127.0.0.1,localhost,::1",
        "HF_HUB_OFFLINE": "1",
        "TOKENIZERS_PARALLELISM": "false",
    }
    trace = []
    reports = []
    out = ROOT / "results" / "ascend" / "evalscope"
    out.mkdir(exist_ok=True, parents=True)
    folder = Path(mkdtemp(prefix="qwen-", dir=out))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler(model, tok, trace)) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            port = server.server_port
            url = f"http://127.0.0.1:{port}/v1/chat/completions"
            for concurrency in (1, 2):
                warmup(port)
                trace.clear()
                work = folder / f"parallel-{concurrency}"
                command = [
                    binary,
                    "perf",
                    "--model",
                    MODEL,
                    "--url",
                    url,
                    "--api",
                    "openai",
                    "--prompt",
                    PROMPT,
                    "--parallel",
                    str(concurrency),
                    "--number",
                    str(args.number),
                    "--max-tokens",
                    "8",
                    "--stream",
                    "--warmup-num",
                    "0",
                    "--no-test-connection",
                    "--tokenizer-path",
                    str(args.model.resolve()),
                    "--outputs-dir",
                    str(work),
                ]
                subprocess.run(command, check=True, env=env)
                reports.append(summary(work, trace, args.number))
        finally:
            server.shutdown()
            worker.join()
    report = {
        "device": args.device,
        "model": "Qwen2.5-0.5B-Instruct",
        "mode": "loopback SSE, serialized greedy decoding, one separate warmup per group",
        "groups": reports,
    }
    dest = folder / "comparison.json"
    dest.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("CPU/NPU 设备选择与客户端无关，服务使用", args.device)
    print("对照摘要", dest.relative_to(ROOT))


if __name__ == "__main__":
    main()
