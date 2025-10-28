# Deployment Checklist for RunPod

Complete step-by-step deployment guide for your RAG system on RunPod.

## 📋 Pre-Deployment Checklist

### Local Preparation
- [ ] Prepare all `.docx` or `.pdf` documents
- [ ] Verify documents are in English, French, or Hebrew
- [ ] Total size of documents is reasonable (< 50GB)
- [ ] Have RunPod account ready

### RunPod Instance Setup
- [ ] Create RunPod instance with:
  - GPU: RTX 4090 or better (16GB+ VRAM)
  - Container Disk: 50 GB minimum
  - Volume Disk: 100 GB
  - Exposed Ports: 8000, 6333
- [ ] Note your RunPod instance ID and URL

## 🚀 Step-by-Step Deployment

### Step 1: Connect to RunPod

```bash
# Via SSH (recommended)
ssh root@[runpod-ip] -p [runpod-port]

# Or use RunPod web terminal
# Click "Connect" in RunPod dashboard
```

### Step 2: Upload Project Files

**Option A: Using Git (if you have a repo)**
```bash
cd /workspace
git clone [your-repo-url] rag_project
cd rag_project
```

**Option B: Using SCP**
```bash
# From your local machine
scp -P [runpod-port] -r ./closed-gpt/* root@[runpod-ip]:/workspace/rag_project/
```

**Option C: Manual Upload via RunPod UI**
1. Use RunPod file browser
2. Upload to `/workspace/rag_project/`

### Step 3: Run Setup Script

```bash
cd /workspace/rag_project
chmod +x setup.sh
./setup.sh
```

**Expected Duration**: 15-30 minutes

**What happens:**
- Installs Python packages
- Downloads Qdrant
- Downloads Llama 3.1 8B model (~16GB)
- Downloads embedding model (~2GB)
- Creates directory structure

**Verify setup:**
```bash
# Check directory structure
ls -la /workspace/rag_project/

# Check if Qdrant is running
curl http://localhost:6333/collections

# Check if models are downloaded
ls -la /workspace/rag_project/models/
```

### Step 4: Upload Documents

```bash
# Create documents directory if not exists
mkdir -p /workspace/rag_project/documents

# Upload documents via SCP
# From your local machine:
scp -P [runpod-port] *.docx root@[runpod-ip]:/workspace/rag_project/documents/

# Verify upload
ls -lh /workspace/rag_project/documents/
```

### Step 5: Index Documents

```bash
cd /workspace/rag_project
python src/indexer.py
```

**Expected Duration**: 30-60 minutes for 10,000 pages

**Monitor progress:**
```bash
# In another terminal, watch GPU usage
nvidia-smi -l 1

# Watch memory usage
watch -n 1 free -h
```

**Expected Output:**
```
🚀 Page-Level Document Indexer for RunPod RAG System
📚 Found 10 documents to index
Processing documents: 100%|██████████| 10/10
✅ Indexing complete!
   Documents processed: 10
   Total pages indexed: 9870
```

**Verify indexing:**
```bash
# Check Qdrant collection
curl http://localhost:6333/collections/documents

# Should show points_count > 0
```

### Step 6: Start API Server

```bash
cd /workspace/rag_project
python src/api_server.py
```

**Expected Output:**
```
🚀 RAG System API Server
📡 Starting server on http://0.0.0.0:8000
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Keep server running:**
```bash
# Option A: Use tmux/screen
tmux new -s rag_api
python src/api_server.py
# Press Ctrl+B, then D to detach

# Option B: Use nohup
nohup python src/api_server.py > /workspace/rag_project/logs/api.log 2>&1 &
```

### Step 7: Test API

**From RunPod terminal:**
```bash
python test_api.py
```

**From your local machine:**
```bash
# Update API_BASE_URL in test_api.py
# API_BASE_URL = "http://[your-runpod-id].runpod.net:8000"

python test_api.py
```

**Or test with curl:**
```bash
curl http://[your-runpod-id].runpod.net:8000/health
```

### Step 8: Access API Documentation

Open in browser:
```
http://[your-runpod-id].runpod.net:8000/docs
```

## ✅ Post-Deployment Verification

### System Health Checks

```bash
# 1. Check Qdrant is running
curl http://localhost:6333/collections
# Should return JSON with collections

# 2. Check API is running
curl http://localhost:8000/health
# Should return {"status": "healthy", ...}

# 3. Check GPU usage
nvidia-smi
# Should show Python process using GPU

# 4. Check disk space
df -h /workspace
# Should have enough space remaining

# 5. Test a query
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "test", "top_k": 5}'
# Should return search results
```

### Performance Benchmarks

Run these to verify system performance:

```python
# Test query speed
import time
import requests

url = "http://localhost:8000/search"
payload = {"query": "test query", "top_k": 5}

start = time.time()
response = requests.post(url, json=payload)
duration = time.time() - start

print(f"Query time: {duration:.2f}s")
# Expected: 1-3 seconds
```

## 🔧 Common Issues & Solutions

### Issue 1: Out of Memory (OOM)

**Symptoms:**
```
RuntimeError: CUDA out of memory
```

**Solutions:**
```python
# Edit src/rag_engine.py
# Reduce GPU memory utilization:
gpu_memory_utilization=0.6  # Instead of 0.8

# Or reduce batch size in src/indexer.py:
batch_size = 10  # Instead of 20
```

### Issue 2: Qdrant Not Starting

**Symptoms:**
```
curl: (7) Failed to connect to localhost port 6333
```

**Solutions:**
```bash
# Check if Qdrant process exists
ps aux | grep qdrant

# Kill and restart
pkill qdrant
qdrant --storage-path /workspace/rag_project/qdrant_storage &

# Wait 5 seconds and test
sleep 5
curl http://localhost:6333/collections
```

### Issue 3: API Not Accessible Externally

**Symptoms:**
- Can access from RunPod terminal
- Cannot access from browser

**Solutions:**
1. Check RunPod port configuration
2. Ensure port 8000 is exposed in RunPod dashboard
3. Use correct URL format: `http://[pod-id].runpod.net:8000`

### Issue 4: Slow Indexing

**Expected speeds:**
- RTX 4090: ~150-200 pages/minute
- A100: ~250-300 pages/minute

**If slower:**
```bash
# Check GPU is being used
nvidia-smi

# Check GPU utilization
watch -n 1 nvidia-smi

# Increase batch size if utilization is low
# Edit src/indexer.py: batch_size = 30
```

### Issue 5: Documents Not Found

**Symptoms:**
```
❌ No .docx or .pdf files found
```

**Solutions:**
```bash
# Verify documents path
ls -la /workspace/rag_project/documents/

# Check file permissions
chmod -R 755 /workspace/rag_project/documents/

# Verify file extensions
find /workspace/rag_project/documents/ -name "*.docx" -o -name "*.pdf"
```

## 🔄 Maintenance

### Re-indexing After Adding Documents

```bash
# Stop API server (if running)
pkill -f api_server.py

# Add new documents to documents/
# ...

# Re-index (this will recreate the collection)
python src/indexer.py

# Restart API server
python src/api_server.py
```

### Backup Vector Database

```bash
# Backup Qdrant storage
tar -czf qdrant_backup_$(date +%Y%m%d).tar.gz \
  /workspace/rag_project/qdrant_storage

# Move to volume storage
mv qdrant_backup_*.tar.gz /workspace/backups/
```

### Update System

```bash
cd /workspace/rag_project

# Pull latest code (if using git)
git pull

# Restart services
pkill -f api_server.py
pkill qdrant

# Start Qdrant
qdrant --storage-path /workspace/rag_project/qdrant_storage &

# Start API
python src/api_server.py
```

## 📊 Monitoring

### Set Up Monitoring Script

Create `monitor.sh`:
```bash
#!/bin/bash
while true; do
    clear
    echo "=== RAG System Status ==="
    echo ""
    echo "GPU Usage:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader
    echo ""
    echo "API Status:"
    curl -s http://localhost:8000/health | jq
    echo ""
    echo "Qdrant Status:"
    curl -s http://localhost:6333/collections | jq
    echo ""
    sleep 5
done
```

Run it:
```bash
chmod +x monitor.sh
./monitor.sh
```

## 🎯 Production Readiness

Before going to production:

- [ ] Test all three API routes
- [ ] Verify query response times (< 3s)
- [ ] Check GPU memory usage (< 90%)
- [ ] Test with various languages (EN, FR, HE)
- [ ] Verify keyword search accuracy
- [ ] Test with edge cases (very long queries, etc.)
- [ ] Set up monitoring
- [ ] Document any custom configurations
- [ ] Create backup of indexed data

## 📝 Deployment Log Template

Keep a log of your deployment:

```
Deployment Date: _______________
RunPod Instance ID: _______________
GPU Type: _______________
Total Documents: _______________
Total Pages Indexed: _______________
Indexing Duration: _______________
Average Query Time: _______________
Issues Encountered: _______________
Notes: _______________
```

---

**Need Help?**
1. Check logs: `/workspace/rag_project/logs/`
2. Review API docs: `/docs` endpoint
3. Test individual components with Python shell
4. Monitor GPU with `nvidia-smi -l 1`

