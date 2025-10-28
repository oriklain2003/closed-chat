# Quick Reference Guide

Fast reference for common tasks and commands.

## 🚀 First Time Setup

```bash
cd /workspace/rag_project
./setup.sh                          # 15-30 min
# Upload documents to documents/
python src/indexer.py               # 30-60 min for 10k pages
python src/api_server.py            # Start server
```

## ⚡ Daily Usage

```bash
./quickstart.sh                     # Start all services
python test_api.py                  # Test system
./stop_services.sh                  # Stop services (optional)
```

## 🔧 Common Commands

### Start Services
```bash
# Start Qdrant
qdrant --storage-path /workspace/rag_project/qdrant_storage &

# Start API (foreground)
python src/api_server.py

# Start API (background)
nohup python src/api_server.py > logs/api.log 2>&1 &
```

### Stop Services
```bash
pkill qdrant
pkill -f api_server.py
```

### Check Status
```bash
# Qdrant
curl http://localhost:6333/collections

# API
curl http://localhost:8000/health

# Processes
ps aux | grep -E "qdrant|api_server"

# GPU
nvidia-smi
```

### View Logs
```bash
tail -f logs/qdrant.log
tail -f logs/api.log
tail -f logs/*.log                  # Both
```

## 📡 API Quick Reference

### Route 1: Semantic Search
```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "your question", "top_k": 5}'
```

### Route 2: Keyword Search
```bash
curl -X POST "http://localhost:8000/search/keyword" \
  -H "Content-Type: application/json" \
  -d '{"keyword": "security", "top_k": 10}'
```

### Route 3: Specific Documents
```bash
curl -X POST "http://localhost:8000/search/specific" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "your question",
    "document_ids": ["id1", "id2"],
    "top_k": 5
  }'
```

## 🔄 Maintenance

### Re-index Documents
```bash
./stop_services.sh
# Add/remove documents in documents/
python src/indexer.py
./quickstart.sh
```

### Backup
```bash
tar -czf backup_$(date +%Y%m%d).tar.gz qdrant_storage/
mv backup_*.tar.gz backups/
```

### Clear Index
```bash
./stop_services.sh
rm -rf qdrant_storage/*
python src/indexer.py               # Re-index
./quickstart.sh
```

## 🐛 Troubleshooting

### Out of Memory
```python
# Edit src/rag_engine.py
gpu_memory_utilization=0.6          # Lower from 0.8
```

### Qdrant Won't Start
```bash
pkill qdrant
rm -rf qdrant_storage/lock
qdrant --storage-path /workspace/rag_project/qdrant_storage &
```

### API Not Responding
```bash
pkill -f api_server.py
sleep 2
python src/api_server.py
```

### Slow Queries
```python
# Edit API requests
"top_k": 3                          # Reduce from 5
"score_threshold": 0.7              # Increase from 0.5
```

## 📊 Monitoring

### Check System Health
```bash
# Quick status
curl http://localhost:8000/health | jq

# GPU usage
watch -n 1 nvidia-smi

# Memory
free -h

# Disk space
df -h /workspace
```

### Performance Metrics
```bash
# Query speed test
time curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "test", "top_k": 5}'

# Collection stats
curl http://localhost:6333/collections/documents | jq
```

## 🎯 File Locations

```
Config Files:
  src/indexer.py          - Indexing configuration
  src/rag_engine.py       - RAG configuration
  src/api_server.py       - API configuration

Data:
  documents/              - Upload documents here
  qdrant_storage/         - Vector database
  models/                 - LLM and embeddings
  
Logs:
  logs/qdrant.log         - Qdrant logs
  logs/api.log            - API logs
  
Scripts:
  setup.sh                - Initial setup
  quickstart.sh           - Start services
  stop_services.sh        - Stop services
  test_api.py             - Test API
```

## 📞 URLs

```
Local:
  API: http://localhost:8000
  Docs: http://localhost:8000/docs
  Qdrant: http://localhost:6333

RunPod:
  API: http://[pod-id].runpod.net:8000
  Docs: http://[pod-id].runpod.net:8000/docs
```

## 🎓 Best Practices

1. **Always backup before re-indexing**
2. **Monitor GPU memory during operations**
3. **Use quickstart.sh for daily operations**
4. **Check logs if something fails**
5. **Test with test_api.py after changes**

## 💡 Tips

- Use `/docs` endpoint for interactive testing
- Start with keyword search for exploration
- Increase `top_k` if you get "No results"
- Lower `score_threshold` if confidence is low
- Use `case_sensitive: true` for exact matches
- Collect document IDs for targeted follow-up queries

## 📚 Documentation

- `README.md` - Full documentation
- `DEPLOYMENT.md` - Deployment guide
- `EXAMPLES.md` - Usage examples
- `PROJECT_STRUCTURE.md` - Project layout
- `QUICK_REFERENCE.md` - This file

---

**Last Updated**: October 2025

