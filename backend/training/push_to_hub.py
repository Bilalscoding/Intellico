"""Publish a locally trained adapter and tokenizer to an explicitly selected Hub repository."""

import argparse
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default=os.getenv("HF_PUBLISH_REPO_ID"))
    parser.add_argument(
        "--adapter-dir", type=Path,
        default=Path(__file__).resolve().parent / "models" / "adapters" / "qwen-1.5b",
    )
    args = parser.parse_args()
    if not args.repo_id:
        parser.error("Set --repo-id or HF_PUBLISH_REPO_ID.")
    if not (args.adapter_dir / "adapter_config.json").is_file():
        parser.error("The adapter directory must contain adapter_config.json.")

    from huggingface_hub import HfApi

    api = HfApi(token=os.getenv("HUGGINGFACE_TOKEN"))
    api.create_repo(args.repo_id, private=True, exist_ok=True)
    api.upload_folder(
        repo_id=args.repo_id,
        folder_path=args.adapter_dir,
        allow_patterns=[
            "adapter_config.json", "adapter_model.safetensors", "adapter_model.bin",
            "tokenizer*", "special_tokens_map.json", "vocab.json", "merges.txt",
            "added_tokens.json", "chat_template.jinja", "README.md",
        ],
        commit_message="Upload Intellico fine-tuned adapter and tokenizer",
    )


if __name__ == "__main__":
    main()
