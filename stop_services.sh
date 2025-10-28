#!/bin/bash
# Stop all RAG system services

echo "🛑 Stopping RAG System Services..."

# Stop API Server
if pgrep -f "api_server.py" > /dev/null; then
    echo "   Stopping API server..."
    pkill -f "api_server.py"
    echo "   ✅ API server stopped"
else
    echo "   ℹ️  API server not running"
fi

# Stop Qdrant
if pgrep -x "qdrant" > /dev/null; then
    echo "   Stopping Qdrant..."
    pkill qdrant
    echo "   ✅ Qdrant stopped"
else
    echo "   ℹ️  Qdrant not running"
fi

echo ""
echo "✅ All services stopped"

