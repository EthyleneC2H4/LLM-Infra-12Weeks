"""选修 · 对照实际 Qwen 分词器与配置。默认只读本地，不下载权重。"""

import argparse
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, help="已有的 Qwen2.5-0.5B-Instruct 模型目录")
    parser.add_argument("--text", default="大模型推理为什么慢？")
    parser.add_argument(
        "--fetch-tokenizer", action="store_true", help="仅在缺文件时获取官方词表和配置"
    )
    parser.add_argument(
        "--generate", action="store_true", help="只用本地 safetensors 权重做一次真实生成"
    )
    args = parser.parse_args()
    os.environ.setdefault("USE_TF", "0")
    os.environ.setdefault("USE_FLAX", "0")
    from huggingface_hub import constants, snapshot_download
    from tokenizers import Tokenizer

    root = Path(constants.HF_HUB_CACHE) / "models--Qwen--Qwen2.5-0.5B-Instruct" / "snapshots"
    paths = [args.path] if args.path else sorted(root.glob("*"))

    def available(p):
        good = all((p / f).is_file() for f in ["config.json", "tokenizer.json"])
        return good and (not args.generate or (p / "model.safetensors").is_file())

    folder = next((p for p in paths if available(p)), None)
    if folder is None and args.fetch_tokenizer and not args.generate:
        folder = Path(
            snapshot_download(
                "Qwen/Qwen2.5-0.5B-Instruct",
                allow_patterns=[
                    "config.json",
                    "tokenizer.json",
                    "tokenizer_config.json",
                    "vocab.json",
                    "merges.txt",
                ],
            )
        )
    if folder is None:
        raise SystemExit(
            "没有匹配的本地文件。仅看分词可加 --fetch-tokenizer，生成需 --path 指定已有权重目录。"
        )
    cfg = json.loads((folder / "config.json").read_text())
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    ids = tok.encode(args.text, add_special_tokens=False).ids
    head = cfg.get("head_dim", cfg["hidden_size"] // cfg["num_attention_heads"])
    per_token = 2 * cfg["num_hidden_layers"] * cfg["num_key_value_heads"] * head * 2
    print(
        json.dumps(
            {
                "text": args.text,
                "raw_token_ids": ids,
                "tokens": len(ids),
                "roundtrip": tok.decode(ids, skip_special_tokens=False),
                "layers": cfg["num_hidden_layers"],
                "q_heads": cfg["num_attention_heads"],
                "kv_heads": cfg["num_key_value_heads"],
                "head_dim": head,
                "kv_bytes_per_token_16bit": per_token,
                "kv_4096_MiB_16bit": per_token * 4096 / 2**20,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if args.generate:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        chat = AutoTokenizer.from_pretrained(
            folder, local_files_only=True, trust_remote_code=False, fix_mistral_regex=False
        )
        net = AutoModelForCausalLM.from_pretrained(
            folder,
            local_files_only=True,
            trust_remote_code=False,
            use_safetensors=True,
            dtype=torch.float32,
        ).eval()
        prompt = chat.apply_chat_template(
            [{"role": "user", "content": args.text}],
            add_generation_prompt=True,
            return_tensors="pt",
        )
        with torch.inference_mode():
            out = net.generate(
                input_ids=prompt,
                attention_mask=torch.ones_like(prompt),
                max_new_tokens=24,
                pad_token_id=chat.pad_token_id
                if chat.pad_token_id is not None
                else chat.eos_token_id,
                do_sample=False,
                use_cache=True,
            )
        generated = out[0, prompt.size(1) :]
        print("带聊天模板的输入 token 数", prompt.size(1), "新增 token 数", generated.numel())
        print(chat.decode(generated, skip_special_tokens=True))


if __name__ == "__main__":
    main()
