#!/bin/bash
# Quick Start Script - For users who already ran setup.sh
# This script starts all services

set -e

echo "🚀 Starting RAG System Services..."
echo ""

# Check if setup was completed
if [ ! -d "/workspace/rag_project/models/llama-3.1-8b" ]; then
    echo "❌ Models not found. Please run setup.sh first:"
    echo "   ./setup.sh"
    exit 1
fi

# Start Qdrant
echo "📦 Starting Qdrant vector database..."
if pgrep -x "qdrant" > /dev/null; then
    echo "   ✅ Qdrant already running"
else
    nohup qdrant --storage-path /workspace/rag_project/qdrant_storage > /workspace/rag_project/logs/qdrant.log 2>&1 &
    echo "   ⏳ Waiting for Qdrant to start..."
    sleep 3
    echo "   ✅ Qdrant started"
fi
#done