#!/bin/bash
# Download Models Script
# Run this if you already installed dependencies and just need models

set -e  # Exit on error

echo "🤖 Starting Model Download..."
echo ""

# First, fix PyTorch compatibility for Qwen2
echo "🔧 Upgrading PyTorch for Qwen2 compatibility..."
pip install --upgrade torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

echo "🔧 Upgrading transformers for Qwen2 support..."
pip install --upgrade "transformers>=4.37.0"

echo "🔧 Reinstalling vLLM for new PyTorch version..."
pip uninstall -y vllm
pip install vllm --no-cache-dir

# Create directories if they don't exist
mkdir -p /workspace/rag_project/{models,qdrant_storage,logs}

# Check if Qdrant is running, if not start it
if ! pgrep -x "qdrant" > /dev/null; then
    echo "🐳 Starting Qdrant vector database..."
    
    # Check if Qdrant binary exists
    if [ ! -f "/usr/local/bin/qdrant" ]; then
        echo "Installing Qdrant..."
        cd /tmp
        wget -q https://github.com/qdrant/qdrant/releases/download/v1.7.4/qdrant-x86_64-unknown-linux-gnu.tar.gz
        tar -xzf qdrant-x86_64-unknown-linux-gnu.tar.gz
        mv qdrant /usr/local/bin/
        rm qdrant-x86_64-unknown-linux-gnu.tar.gz
    fi
    
    # Start Qdrant
    nohup qdrant --storage-path /workspace/rag_project/qdrant_storage > /workspace/rag_project/logs/qdrant.log 2>&1 &
    echo "⏳ Waiting for Qdrant to start..."
    sleep 5
    curl -s http://localhost:6333/collections || echo "⚠️ Qdrant starting..."
else
    echo "✅ Qdrant already running"
fi

echo ""
echo "📥 Downloading Qwen2 7B Instruct (~14GB, may take 10-20 minutes)..."
huggingface-cli download \
    Qwen/Qwen2-7B-Instruct \
    --local-dir /workspace/rag_project/models/qwen2-7b-instruct \
    --local-dir-use-symlinks False

echo ""
echo "📥 Downloading multilingual embedding model (~2GB)..."
python3 -c "
from sentence_transformers import SentenceTransformer
print('Loading model...')
model = SentenceTransformer('intfloat/multilingual-e5-large')
print('Saving model...')
model.save('/workspace/rag_project/models/embeddings')
print('✅ Embedding model downloaded')
"

echo ""
echo "✅ Model download complete!"
echo ""
echo "📝 Next steps:"
echo "1. Upload your documents to: /workspace/rag_project/documents/"
echo "2. Run indexing: cd /workspace/rag_project && python src/indexer.py"
echo "3. Start API server: python src/api_server.py"
echo ""
echo "🌐 Access URLs:"
echo "   - API: http://[your-runpod-id].runpod.net:8000"
echo "   - Docs: http://[your-runpod-id].runpod.net:8000/docs"

