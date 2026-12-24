"""W12 · 只在 127.0.0.1 临时端口运行的 HTTP/SSE 实验。结束即关闭。"""

import csv
import json
import math
import threading
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import product
from time import perf_counter

import torch
from inference import prompt_ids
from tiny import ANSWER, OUT, decode, init, stream
from training import base


def handler(model, cache):
    single_worker = threading.Lock()

    class Demo(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_event(self, event):
            self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode("utf-8"))
            self.wfile.flush()

        def do_POST(self):
            if self.path != "/generate":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 256:
                self.send_error(400)
                return
            payload = json.loads(self.rfile.read(length))
            n, number = payload["length"], payload["number"]
            if n not in (6, 64) or not 0 <= number < 10000:
                self.send_error(400)
                return
            prompt = prompt_ids(n, number)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.send_event({"role": "assistant"})  # 有事件，但还没有 token
            queued = perf_counter()
            with single_worker, torch.inference_mode():
                wait = (perf_counter() - queued) * 1000
                for token, _, _, _ in stream(model, prompt, ANSWER, cache):
                    self.send_event({"id": int(token.item())})
            self.send_event({"done": True, "queue_ms": wait})

    return Demo


def request(port, length, sample_id):
    conn = HTTPConnection("127.0.0.1", port, timeout=15)
    number = (4082 + 73 * sample_id) % 10000
    data = json.dumps({"length": length, "number": number})
    times, tokens = [], []
    wait = None
    start = perf_counter()
    try:
        conn.request("POST", "/generate", data, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(response.status)
        for line in response:
            if not line.startswith(b"data: "):
                continue
            message = json.loads(line[6:])
            if "id" in message:  # token 0 也是有效内容
                times.append(perf_counter())
                tokens.append(message["id"])
            if message.get("done"):
                wait = message["queue_ms"]
                break
    finally:
        conn.close()
    if len(times) != ANSWER or wait is None:
        raise RuntimeError("事件丢失，请检查服务端")
    elapsed = (times[-1] - start) * 1e3
    first = (times[0] - start) * 1e3
    return {
        "request": sample_id,
        "output": decode(tokens),
        "token_count": len(tokens),
        "ttft_ms": first,
        "tpot_ms": (elapsed - first) / (len(tokens) - 1),
        "last_token_ms": elapsed,
        "queue_ms": wait,
    }


def percentile(series, q):
    """经验分位数用 nearest rank，样本数少时尾部波动很大。"""
    return sorted(series)[math.ceil(q * len(series)) - 1]


def w12(requests=24, concurrency=4, repeat=1, no_cache=False, save_to=None):
    init()
    model, seed, steps = base()
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler(model, not no_cache))
    port = server.server_port
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    raw, summary = [], []
    thread.start()
    try:
        cases = list(product((6, 64), (1, concurrency)))
        for run in range(1, repeat + 1):
            for length, c in cases if run % 2 else cases[::-1]:
                with ThreadPoolExecutor(max_workers=c) as pool:
                    # 每组先发一轮并发预热，预热不进统计。
                    list(pool.map(lambda i, n=length: request(port, n, i), range(c)))
                    start = perf_counter()
                    rows = list(
                        pool.map(lambda i, n=length: request(port, n, i), range(requests))
                    )
                    span = perf_counter() - start
                label = {
                    "run": run,
                    "input_tokens": length,
                    "concurrency": c,
                    "cache": not no_cache,
                }
                raw.extend([{**label, **r} for r in rows])
                stats = {}
                for key in ("ttft_ms", "tpot_ms", "queue_ms"):
                    for pct in (50, 95):
                        stats[key + "_" + str(pct)] = round(
                            percentile([r[key] for r in rows], pct / 100), 4
                        )
                total = sum(r["token_count"] for r in rows)
                summary.append(
                    dict(
                        **label,
                        success=len(rows),
                        tokens=total,
                        wall_s=span,
                        output_tokens_s=round(total / span, 1),
                        **stats,
                    )
                )
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    save_to = save_to or OUT / "w12-base"
    save_to.parent.mkdir(exist_ok=True, parents=True)
    for suffix, records in [("-raw.csv", raw), ("-summary.csv", summary)]:
        with save_to.with_name(save_to.name + suffix).open(
            "w", encoding="utf-8", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    return {
        "seed": seed,
        "base_steps": steps,
        "mode": "loopback SSE, serialized CPU, closed loop",
        "output_tokens_per_request": ANSWER,
        "results": summary,
        "csv": [save_to.name + s for s in ("-raw.csv", "-summary.csv")],
    }
