"""只取课程使用的六份官方文件。默认实验都在离线模式下运行。"""

import hashlib
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / ".models" / "qwen-0.5b"
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
SOURCES = {
    "modelscope": f"https://modelscope.cn/models/{MODEL}/resolve/42b20c455bebea0819581177313a91e263bd2e04",
    "hf": f"https://huggingface.co/{MODEL}/resolve/c89bee90d9f811437d9735454613c35b4a3c4dc8",
}
SHA256 = {
    "config.json": "18e18afcaccafade98daf13a54092927904649e1dd4eba8299ab717d5d94ff45",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "merges.txt": "599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
    "model.safetensors": "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe",
}


def verify(path, name):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SHA256[name]:
        raise ValueError(f"{name} 与固定版不符，未覆盖已有文件。请检查版本或指定新目录。")


def missing_files(folder):
    return [name for name in SHA256 if not (folder / name).is_file()]


def require_model(folder):
    missing = missing_files(folder)
    if missing:
        raise ValueError(
            f"缺少 {missing[0]}，请先运行 python3 labs/qwen_lab.py fetch，或用 --model 指定完整目录。"
        )
    for name in SHA256:
        verify(folder / name, name)


def fetch(folder, source):
    folder.mkdir(parents=True, exist_ok=True)
    pending = missing_files(folder)
    for name in SHA256:
        if name not in pending:
            verify(folder / name, name)
    for name in pending:
        print(f"下载 {name}", flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            candidate = Path(temp) / name
            with (
                urlopen(f"{SOURCES[source]}/{name}", timeout=90) as response,
                candidate.open("wb") as dst,
            ):
                shutil.copyfileobj(response, dst, 1024 * 1024)
            verify(candidate, name)
            candidate.replace(folder / name)
    print("已核对六个文件。接下来可以离线实验。")
