"""在本机回环地址验证模型和适配器真的接入了服务。单线程，仅供练习。"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.request import ProxyHandler, Request, build_opener


def server(port, stage, answer):
    class Tickets(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/route":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 4096:
                    raise ValueError
                obj = json.loads(self.rfile.read(size))
                text = obj["text"]
                if not isinstance(text, str) or not text.strip() or len(text) > 512:
                    raise ValueError
            except (TypeError, ValueError, KeyError):
                self.send_error(400, "Expected a text field with 1-512 characters")
                return
            result = {"stage": stage, **answer(text)}
            data = json.dumps(result, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return HTTPServer(("127.0.0.1", port), Tickets)


def request(port, text):
    body = json.dumps({"text": text}, ensure_ascii=False).encode()
    req = Request(
        f"http://127.0.0.1:{port}/route",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with build_opener(ProxyHandler({})).open(req, timeout=120) as r:
        return json.load(r)


def serve(model, tok, stage, port, smoke, text):
    from .engine import predict

    def answer(message):
        return predict(model, tok, [message])[0]

    with server(0 if smoke else port, stage, answer) as http:
        if not smoke:
            print(
                f"已加载 {stage} · http://127.0.0.1:{http.server_port}/route · Ctrl+C 结束",
                flush=True,
            )
            try:
                http.serve_forever()
            except KeyboardInterrupt:
                pass
            return
        # 临时端口真的收发一次 HTTP 请求，再和同一实例的直接调用比较。
        worker = Thread(target=http.handle_request, daemon=True)
        worker.start()
        received = request(http.server_port, text)
        worker.join(timeout=5)
        if received != {"stage": stage, **answer(text)}:
            raise ValueError("HTTP 与直接调用不一致，检查路由和模型加载")
        return {**received, "http_matches_direct": True}
