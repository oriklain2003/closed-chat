#!/usr/bin/env python3
"""
Build a fully offline plug_and_play package containing:
 - Project code (src, documents, README, requirements)
 - Qdrant Linux binary (bin/qdrant)
 - Miniforge installer for Linux (bin/Miniforge3-Linux-x86_64.sh)
 - Models (models/embeddings, models/qwen2-7b-instruct)
 - Linux wheels for requirements (wheels/cp310 and wheels/cp311)
 - Offline runner script (run_offline.sh)

Run this on an internet-connected machine. Then copy the `plug_and_play` folder
to the offline GPU server and run:  bash ./run_offline.sh
"""

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

try:
    import requests
except Exception:  # pragma: no cover
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests  # type: ignore


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)


def extract_qdrant(tar_path: Path, bin_dest: Path) -> None:
    bin_dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tf:
        member = next((m for m in tf.getmembers() if m.name.endswith("/qdrant") or m.name == "qdrant"), None)
        if member is None:
            # try top-level
            for m in tf.getmembers():
                if os.path.basename(m.name) == "qdrant":
                    member = m
                    break
        if member is None:
            raise RuntimeError("qdrant binary not found in archive")
        tf.extract(member, path=bin_dest.parent)
        # Move to exact destination if needed
        src_path = bin_dest.parent / member.name
        if src_path.is_dir():
            candidate = src_path / "qdrant"
        else:
            candidate = src_path
        shutil.move(str(candidate), str(bin_dest))
    try:
        os.chmod(bin_dest, 0o755)
    except Exception:
        pass


def copy_tree(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def ensure_hf() -> None:
    try:
        import huggingface_hub  # noqa: F401
    except Exception:  # pragma: no cover
        subprocess.check_call([sys.executable, "-m", "pip", "install", "huggingface_hub>=0.23.0"])


def download_hf_model(repo_id: str, dest_dir: Path, token: str | None) -> None:
    ensure_hf()
    from huggingface_hub import snapshot_download

    dest_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=repo_id,
        local_dir=str(dest_dir),
        local_dir_use_symlinks=False,
        token=token,
        resume_download=True,
        allow_patterns=None,
    )


def pip_download_wheels(requirements: Path, wheels_dir: Path, py_versions: list[str]) -> None:
    wheels_dir.mkdir(parents=True, exist_ok=True)
    for pyver in py_versions:
        target = wheels_dir / pyver
        target.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable,
            "-m",
            "pip",
            "download",
            "-r",
            str(requirements),
            "-d",
            str(target),
            "--only-binary=:all:",
            "--platform",
            "manylinux2014_x86_64",
            "--python-version",
            pyver,
            "--abi",
            f"cp{pyver}"
        ]
        print(f"Downloading wheels for cp{pyver} -> {target}")
        try:
            subprocess.check_call(cmd)
        except subprocess.CalledProcessError:
            print(f"Warning: wheel download incomplete for cp{pyver}. Some packages may require manual wheels.")


def write_runner(src_runner: Path, dest_runner: Path) -> None:
    # Prefer copying maintained runner from repo; fallback to a minimal one if missing
    if src_runner.exists():
        shutil.copy2(src_runner, dest_runner)
    else:
        content = """#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/scripts/run_plug_and_play.sh"
"""
        dest_runner.write_text(content)
    try:
        os.chmod(dest_runner, 0o755)
    except Exception:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Build fully offline plug_and_play package")
    parser.add_argument("--output", default="plug_and_play", help="Output directory name")
    parser.add_argument("--embedding-repo", default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    parser.add_argument("--llm-repo", default="Qwen/Qwen2-7B-Instruct")
    parser.add_argument("--hf-token", default=os.environ.get("HUGGINGFACE_TOKEN"))
    parser.add_argument("--skip-models", action="store_true", help="Skip model downloads")
    parser.add_argument("--qdrant-version", default="v1.7.4")
    parser.add_argument("--miniforge-url", default="https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    out_dir = project_root / args.output
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) Create structure
    (out_dir / "src").mkdir(exist_ok=True)
    (out_dir / "documents").mkdir(exist_ok=True)
    (out_dir / "models").mkdir(exist_ok=True)
    (out_dir / "qdrant_storage").mkdir(exist_ok=True)
    (out_dir / "logs").mkdir(exist_ok=True)
    (out_dir / "bin").mkdir(exist_ok=True)
    (out_dir / "wheels" / "cp310").mkdir(parents=True, exist_ok=True)
    (out_dir / "wheels" / "cp311").mkdir(parents=True, exist_ok=True)

    # 2) Copy code & docs
    print("Copying project code and docs...")
    copy_tree(project_root / "src", out_dir / "src")
    if (project_root / "documents").exists():
        copy_tree(project_root / "documents", out_dir / "documents")
    for name in ["requirements.txt", "README.md"]:
        src_file = project_root / name
        if src_file.exists():
            shutil.copy2(src_file, out_dir / name)

    # 3) Runner
    print("Writing runner script...")
    write_runner(project_root / "scripts" / "run_plug_and_play.sh", out_dir / "run_offline.sh")

    # 4) Qdrant
    print("Downloading Qdrant binary...")
    qdrant_url = f"https://github.com/qdrant/qdrant/releases/download/{args.qdrant_version}/qdrant-x86_64-unknown-linux-gnu.tar.gz"
    tar_path = out_dir / "bin" / "qdrant.tar.gz"
    download_file(qdrant_url, tar_path)
    extract_qdrant(tar_path, out_dir / "bin" / "qdrant")
    try:
        tar_path.unlink()
    except Exception:
        pass

    # 5) Miniforge installer (Python interpreter)
    print("Downloading Miniforge installer...")
    mf_path = out_dir / "bin" / "Miniforge3-Linux-x86_64.sh"
    download_file(args.miniforge_url, mf_path)

    # 6) Wheels (cp310, cp311)
    print("Downloading Linux wheels for requirements (cp310, cp311)...")
    pip_download_wheels(project_root / "requirements.txt", out_dir / "wheels", ["310", "311"])

    # 7) Models
    if not args.skip_models:
        print("Downloading models from Hugging Face (may require accepted licenses)...")
        try:
            download_hf_model(args.embedding_repo, out_dir / "models" / "embeddings", args.hf_token)
        except Exception as e:
            print(f"Warning: Failed to download embeddings model ({args.embedding_repo}): {e}")
        try:
            download_hf_model(args.llm_repo, out_dir / "models" / "qwen2-7b-instruct", args.hf_token)
        except Exception as e:
            print(f"Warning: Failed to download LLM model ({args.llm_repo}): {e}")
            print("If this model requires license acceptance, login with:  huggingface-cli login")

    print("\nDone. Package ready at:", out_dir)
    print("On the GPU server (offline), run:  bash ./run_offline.sh")


if __name__ == "__main__":
    main()


