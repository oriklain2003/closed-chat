#!/bin/bash
# RunPod Startup Script
# Run this every time you spin up the pod
# Persistent data in /workspace/rag_project is preserved
# Base image: runpod/pytorch:2.1.1-py3.10-cuda12.1.1-devel-ubuntu22.04

set -e  # Exit on error

echo "🚀 RunPod Startup - Installing ephemeral dependencies..."
echo "📋 Base image: PyTorch 2.1.1, Python 3.10, CUDA 12.1.1"

# Install Python dependencies from requirements.txt
echo "📦 Installing Python packages..."
cd /workspace/rag_project
pip install -r requirements.txt --no-cache-dir -q

# Install Qdrant binary if not already in PATH
if ! command -v qdrant &> /dev/null; then
    echo "🐳 Installing Qdrant..."
    cd /tmp
    wget -q https://github.com/qdrant/qdrant/releases/download/v1.7.4/qdrant-x86_64-unknown-linux-gnu.tar.gz
    tar -xzf qdrant-x86_64-unknown-linux-gnu.tar.gz
    mv qdrant /usr/local/bin/
    rm qdrant-x86_64-unknown-linux-gnu.tar.gz
fi

# Start Qdrant with persistent storage
echo "🐳 Starting Qdrant..."
cd /workspace/rag_project
nohup qdrant --storage-path /workspace/rag_project/qdrant_storage > /workspace/rag_project/logs/qdrant.log 2>&1 &

# Wait for Qdrant to be ready
echo "⏳ Waiting for Qdrant to start..."
sleep 5
curl -s http://localhost:6333/collections > /dev/null && echo "✅ Qdrant is running" || echo "⚠️ Qdrant may still be starting..."

# Start API server
echo "🚀 Starting API server..."
cd /workspace/rag_project
nohup python src/api_server.py > /workspace/rag_project/logs/api.log 2>&1 &

# Wait for API to be ready
sleep 3
curl -s http://localhost:8000/health > /dev/null && echo "✅ API server is running" || echo "⚠️ API server may still be starting..."

echo ""
echo "✅ Startup complete!"
echo ""
echo "📊 Service Status:"
echo "   - Qdrant: http://localhost:6333"
echo "   - API: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo ""
echo "📝 Logs:"
echo "   - Qdrant: /workspace/rag_project/logs/qdrant.log"
echo "   - API: /workspace/rag_project/logs/api.log"
echo ""
echo "🔍 Check processes ss:"
echo "   ps aux | grep -E 'qdrant|api_server'"

