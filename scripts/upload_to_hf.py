"""
Script hỗ trợ upload model adapter và dataset lên Hugging Face Hub.
Sử dụng:
    python scripts/upload_to_hf.py --upload-model
    python scripts/upload_to_hf.py --upload-dataset
    python scripts/upload_to_hf.py --upload-all
"""

import argparse
import os
import sys
from huggingface_hub import HfApi

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def upload_lora_model(api: HfApi, username: str, private: bool = False):
    repo_id = f"{username}/qwen2.5-7b-tdtu-lora"
    folder_path = "models/llm_finetuned/final_lora_adapter"
    if not os.path.exists(folder_path):
        print(f"[!] Thư mục {folder_path} không tồn tại.")
        return
    print(f"[*] Đang chuẩn bị tạo repo model: {repo_id}...")
    api.create_repo(repo_id=repo_id, repo_type="model", private=private, exist_ok=True)
    
    print(f"[*] Đang upload toàn bộ files từ '{folder_path}' lên '{repo_id}'...")
    url = api.upload_folder(
        folder_path=folder_path,
        repo_id=repo_id,
        repo_type="model",
        ignore_patterns=[".gitkeep"],
        commit_message="feat: upload Qwen2.5-7B TDTU LoRA adapter"
    )
    print(f"[✓] Hoàn tất upload LoRA Adapter: https://huggingface.co/{repo_id}")
    return url

def upload_dataset(api: HfApi, username: str, private: bool = False):
    repo_id = f"{username}/tdtu-student-qa"
    folder_path = "data/processed/qa"
    if not os.path.exists(folder_path):
        print(f"[!] Thư mục {folder_path} không tồn tại.")
        return
    print(f"[*] Đang chuẩn bị tạo repo dataset: {repo_id}...")
    api.create_repo(repo_id=repo_id, repo_type="dataset", private=private, exist_ok=True)
    
    print(f"[*] Đang upload bộ dữ liệu từ '{folder_path}' lên '{repo_id}'...")
    url = api.upload_folder(
        folder_path=folder_path,
        repo_id=repo_id,
        repo_type="dataset",
        ignore_patterns=[".gitkeep"],
        commit_message="feat: upload TDTU Student QA dataset (1500 items + splits)"
    )
    print(f"[✓] Hoàn tất upload Dataset: https://huggingface.co/datasets/{repo_id}")
    return url

def main():
    parser = argparse.ArgumentParser(description="Upload artifacts to Hugging Face Hub")
    parser.add_argument("--upload-model", action="store_true", help="Upload LoRA adapter")
    parser.add_argument("--upload-dataset", action="store_true", help="Upload QA dataset")
    parser.add_argument("--upload-all", action="store_true", help="Upload both model & dataset")
    parser.add_argument("--private", action="store_true", help="Make repos private")
    parser.add_argument("--token", default=os.getenv("HF_TOKEN", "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"), help="Hugging Face API token")
    args = parser.parse_args()

    api = HfApi(token=args.token)
    try:
        user_info = api.whoami()
        username = user_info.get("name")
        print(f"[*] Đã xác thực Hugging Face với tài khoản: {username}")
    except Exception as e:
        print(f"[!] Lỗi xác thực tài khoản Hugging Face: {e}")
        print("Vui lòng cung cấp --token hợp lệ hoặc chạy 'hf auth login'.")
        sys.exit(1)

    if args.upload_all or (not args.upload_model and not args.upload_dataset):
        upload_lora_model(api, username, private=args.private)
        upload_dataset(api, username, private=args.private)
    else:
        if args.upload_model:
            upload_lora_model(api, username, private=args.private)
        if args.upload_dataset:
            upload_dataset(api, username, private=args.private)

if __name__ == "__main__":
    main()
