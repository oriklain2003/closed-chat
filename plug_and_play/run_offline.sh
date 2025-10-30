#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PNP_DIR="$SCRIPT_DIR"
RAG_HOME="/workspace/rag_project"
LOG_DIR="$RAG_HOME/logs"
QDRANT_STORAGE="$RAG_HOME/qdrant_storage"
WHEELS_DIR_CP310="$PNP_DIR/wheels/cp310"
WHEELS_DIR_CP311="$PNP_DIR/wheels/cp311"
echo "Starting..."
mkdir -p "$RAG_HOME" "$LOG_DIR" "$QDRANT_STORAGE"
(cd "$PNP_DIR" && tar cf - .) | (cd "$RAG_HOME" && tar xpf -)
cd "$RAG_HOME"
PYENV_DIR="$RAG_HOME/pyenv"
PYTHON_BIN="python3"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  if [ -f "$RAG_HOME/bin/Miniforge3-Linux-x86_64.sh" ]; then
    bash "$RAG_HOME/bin/Miniforge3-Linux-x86_64.sh" -b -p "$PYENV_DIR"
    PYTHON_BIN="$PYENV_DIR/bin/python"
  else
    echo "python not found" >&2
    exit 1
  fi
fi
VENV_DIR="$RAG_HOME/.venv"
if [ ! -d "$VENV_DIR" ]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip wheel setuptools >/dev/null
if [ -d "$WHEELS_DIR_CP310" ] || [ -d "$WHEELS_DIR_CP311" ]; then
  PIP_FINDLINKS=()
  [ -d "$WHEELS_DIR_CP310" ] && PIP_FINDLINKS+=(--find-links "$WHEELS_DIR_CP310")
  [ -d "$WHEELS_DIR_CP311" ] && PIP_FINDLINKS+=(--find-links "$WHEELS_DIR_CP311")
  pip install --no-index "${PIP_FINDLINKS[@]}" -r requirements.txt
else
  echo "missing wheels" >&2
  exit 1
fi
QDRANT_BIN=""
if [ -x "$RAG_HOME/bin/qdrant" ]; then
  QDRANT_BIN="$RAG_HOME/bin/qdrant"
elif command -v qdrant >/dev/null 2>&1; then
  QDRANT_BIN="$(command -v qdrant)"
else
  echo "qdrant not found" >&2
  exit 1
fi
if ! pgrep -x "qdrant" >/dev/null 2>&1; then
  nohup "$QDRANT_BIN" --storage-path "$QDRANT_STORAGE" > "$LOG_DIR/qdrant.log" 2>&1 &
  for i in $(seq 1 40); do
    if curl -fsS "http://127.0.0.1:6333/collections" >/dev/null 2>&1; then
      break
    fi
    sleep 0.5
  done
fi
EMBED_DIR="$RAG_HOME/models/embeddings"
LLM_DIR="$RAG_HOME/models/qwen2-7b-instruct"
[ -d "$EMBED_DIR" ] || { echo "missing embeddings" >&2; exit 1; }
[ -d "$LLM_DIR" ] || { echo "missing llm" >&2; exit 1; }
python src/indexer.py
exec python src/api_server.py