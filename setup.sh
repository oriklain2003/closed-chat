#!/bin/bash
# RunPod RAG System Setup Script
# Run this after connecting to your RunPod instance

set -e  # Exit on error

echo "🚀 Starting RunPod RAG Setup..."

# Update system
echo "📦 Updating system packages..."
apt-get update
apt-get install -y git wget curl vim

# Install Python dependencies
pip install --upgrade pip

echo "📦 Installing core dependencies..."
pip install -r requirements.txt

echo "📁 Creating project structure..."
mkdir -p /workspace/rag_project/{src,documents,qdrant_storage,models,logs}

echo "🐳 Setting up Qdrant vector database..."
# Download Qdrant binary
cd /tmp
wget -q https://github.com/qdrant/qdrant/releases/download/v1.7.4/qdrant-x86_64-unknown-linux-gnu.tar.gz
tar -xzf qdrant-x86_64-unknown-linux-gnu.tar.gz
mv qdrant /usr/local/bin/
rm qdrant-x86_64-unknown-linux-gnu.tar.gz

# Start Qdrant in background
nohup qdrant --storage-path /workspace/rag_project/qdrant_storage > /workspace/rag_project/logs/qdrant.log 2>&1 &

echo "⏳ Waiting for Qdrant to start..."
sleep 5

# Check if running
curl -s http://localhost:6333/collections || echo "⚠️ Qdrant starting..."

echo "🤖 Downloading models (this may take 10-30 minutes)..."

# Download Qwen2 7B Instruct (excellent for multi-language including Hebrew/French)
echo "Downloading Qwen2 7B Instruct..."
huggingface-cli download \
    Qwen/Qwen2-7B-Instruct \
    --local-dir /workspace/rag_project/models/qwen2-7b-instruct \
    --local-dir-use-symlinks False

# Download embedding model
echo "Downloading multilingual embedding model..."
python3 << 'EOF'
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('intfloat/multilingual-e5-large')
model.save('/workspace/rag_project/models/embeddings')
print("✅ Embedding model downloaded")
EOF

echo "✅ Setup complete!"
echo ""
echo "📝 Project structure created at: /workspace/rag_project/"
echo "   ├── src/         (Python scripts)"
echo "   ├── documents/   (Upload your .docx files here)"
echo "   ├── qdrant_storage/ (Vector database)"
echo "   ├── models/      (LLM and embedding models)"
echo "   └── logs/        (Application logs)"
echo ""
echo "📝 Next steps:"
echo "1. Upload your .docx documents to: /workspace/rag_project/documents/"
echo "2. Run indexing: cd /workspace/rag_project && python src/indexer.py"
echo "3. Start API server: python src/api_server.py"
echo ""
echo "🌐 Access URLs:"
echo "   - API: http://[your-runpod-id].runpod.net:8000"
echo "   - Docs: http://[your-runpod-id].runpod.net:8000/docs"
echo "   - Qdrant: http://localhost:6333/dashboard"

