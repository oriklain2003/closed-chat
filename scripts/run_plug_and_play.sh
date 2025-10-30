#!/usr/bin/env bash

set -euo pipefail

# Resolve script directory (plug_and_play root)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PNP_DIR="$SCRIPT_DIR"

RAG_HOME="/workspace/rag_project"
LOG_DIR="$RAG_HOME/logs"
QDRANT_STORAGE="$RAG_HOME/qdrant_storage"
WHEELS_DIR_CP310="$PNP_DIR/wheels/cp310"
WHEELS_DIR_CP311="$PNP_DIR/wheels/cp311"

echo "==== Plug-and-Play RAG Startup (Offline) ===="
echo "PNP directory: $PNP_DIR"

# 1) Mirror packaged content into /workspace/rag_project to match hardcoded paths
echo "[1/7] Preparing target directory: $RAG_HOME"
mkdir -p "$RAG_HOME" "$LOG_DIR" "$QDRANT_STORAGE"

echo "Copying project files..."
(cd "$PNP_DIR" && tar cf - .) | (cd "$RAG_HOME" && tar xpf -)

cd "$RAG_HOME"

# 2) Python and venv (prefer packaged Miniforge)
echo "[2/7] Ensuring Python and virtual environment"
PYENV_DIR="$RAG_HOME/pyenv"
PYTHON_BIN="python3"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  if [ -f "$RAG_HOME/bin/Miniforge3-Linux-x86_64.sh" ]; then
    echo "Installing packaged Miniforge to $PYENV_DIR"
    bash "$RAG_HOME/bin/Miniforge3-Linux-x86_64.sh" -b -p "$PYENV_DIR"
    PYTHON_BIN="$PYENV_DIR/bin/python"
  else
    echo "Error: python3 not found and Miniforge installer missing at $RAG_HOME/bin/Miniforge3-Linux-x86_64.sh" >&2
    exit 1
  fi
else
  echo "Found system python3"
fi

VENV_DIR="$RAG_HOME/.venv"
if [ ! -d "$VENV_DIR" ]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip wheel setuptools >/dev/null

# 3) Install dependencies from local wheels
echo "[3/7] Installing Python dependencies from local wheels"
if [ -d "$WHEELS_DIR_CP310" ] || [ -d "$WHEELS_DIR_CP311" ]; then
  PIP_FINDLINKS=()
  [ -d "$WHEELS_DIR_CP310" ] && PIP_FINDLINKS+=(--find-links "$WHEELS_DIR_CP310")
  [ -d "$WHEELS_DIR_CP311" ] && PIP_FINDLINKS+=(--find-links "$WHEELS_DIR_CP311")
  pip install --no-index "${PIP_FINDLINKS[@]}" -r requirements.txt
else
  echo "Error: No local wheels found under $PNP_DIR/wheels. Offline install cannot proceed." >&2
  exit 1
fi

# 4) Qdrant vector DB
echo "[4/7] Ensuring Qdrant is available"
QDRANT_BIN=""
if [ -x "$RAG_HOME/bin/qdrant" ]; then
  QDRANT_BIN="$RAG_HOME/bin/qdrant"
elif command -v qdrant >/dev/null 2>&1; then
  QDRANT_BIN="$(command -v qdrant)"
else
  echo "Error: Qdrant binary not found. Expected at $RAG_HOME/bin/qdrant or in PATH." >&2
  exit 1
fi

if pgrep -x "qdrant" >/dev/null 2>&1; then
  echo "Qdrant already running."
else
  echo "Starting Qdrant (storage: $QDRANT_STORAGE)"
  nohup "$QDRANT_BIN" --storage-path "$QDRANT_STORAGE" > "$LOG_DIR/qdrant.log" 2>&1 &
  for i in $(seq 1 40); do
    if curl -fsS "http://127.0.0.1:6333/collections" >/dev/null 2>&1; then
      echo "Qdrant is up."
      break
    fi
    sleep 0.5
    [ "$i" -eq 40 ] && echo "Warning: could not confirm Qdrant readiness; proceeding." >&2
  done
fi

# 5) Check models
echo "[5/7] Checking models"
EMBED_DIR="$RAG_HOME/models/embeddings"
LLM_DIR="$RAG_HOME/models/qwen2-7b-instruct"
MISSING=0
[ -d "$EMBED_DIR" ] || { echo "Missing embedding model at: $EMBED_DIR"; MISSING=1; }
[ -d "$LLM_DIR" ] || { echo "Missing LLM model at: $LLM_DIR"; MISSING=1; }
[ "$MISSING" -eq 0 ] || { echo "Error: Required models are missing." >&2; exit 1; }

# 6) Run indexer
echo "[6/7] Running indexer"
python src/indexer.py || { echo "Indexer failed." >&2; exit 1; }

# 7) Start API server
echo "[7/7] Starting API server on :8000"
exec python src/api_server.py


