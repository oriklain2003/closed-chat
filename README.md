# RAG System for Multi-Language Document Search

A production-ready RAG (Retrieval-Augmented Generation) system for searching and querying documents in English, French, and Hebrew. Designed for closed network deployment on RunPod with GPU acceleration.

## 🎯 Features

- **Page-Level Indexing**: Each page indexed as a separate document for precise retrieval
- **Multi-Language Support**: English, French, and Hebrew using multilingual embeddings
- **Semantic Search**: Vector-based similarity search with LLM-powered answers
- **Keyword Search**: Fast keyword-based file discovery with occurrence ranking
- **Targeted Queries**: Ask questions about specific documents found via keyword search
- **GPU Accelerated**: Optimized for NVIDIA GPUs (RTX 4090, A100, etc.)
- **Closed Network Ready**: Runs entirely offline after initial setup

## 📋 System Requirements

### RunPod Configuration
- **GPU**: RTX 4090 / A100 / A6000 (16GB+ VRAM)
- **Container Disk**: 50 GB minimum
- **Volume Disk**: 100 GB (for models & documents)
- **Ports**: 8000 (API), 6333 (Qdrant)

### Software Requirements
- CUDA 11.8+
- Python 3.10+
- Docker (optional, for Qdrant)

## 🚀 Deployment Guide

### Step 1: Setup RunPod Instance

1. Create a RunPod instance with the configuration above
2. Connect via SSH or web terminal
3. Upload the project files to `/workspace/rag_project/`

### Step 2: Run Setup Script

```bash
cd /workspace/rag_project
chmod +x setup.sh
./setup.sh
```

The setup script will:
- Install all Python dependencies
- Download and start Qdrant vector database
- Download Llama 3.1 8B model
- Download multilingual embedding model
- Create project directory structure

**Note**: Initial setup takes 15-30 minutes depending on network speed.

### Step 3: Upload Documents

Upload your `.docx` or `.pdf` files to the documents directory:

```bash
# Via SCP from local machine
scp -P [runpod-port] *.docx root@[runpod-ip]:/workspace/rag_project/documents/

# Or use RunPod's web interface to upload files
```

### Step 4: Index Documents

```bash
cd /workspace/rag_project
python src/indexer.py
```

This will:
- Extract pages from all documents
- Generate embeddings for each page
- Store in Qdrant vector database

Expected output:
```
🚀 Page-Level Document Indexer for RunPod RAG System
📚 Found 10 documents to index
   - 10 DOCX files
   - 0 PDF files
Processing documents: 100%|██████████| 10/10
   📄 document1.docx: 987 pages
   ...
✅ Indexing complete!
   Documents processed: 10
   Total pages indexed: 9870
   Average pages per document: 987.0
```

### Step 5: Start API Server

```bash
python src/api_server.py
```

The server will start on port 8000 and be accessible at:
- API: `http://[your-runpod-id].runpod.net:8000`
- Documentation: `http://[your-runpod-id].runpod.net:8000/docs`

## 📡 API Usage

### Route 1: Semantic Search with LLM Answer

Search documents and get AI-generated answers:

```bash
curl -X POST "http://[your-runpod-id].runpod.net:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the main security requirements?",
    "top_k": 5,
    "score_threshold": 0.5
  }'
```

**Response:**
```json
{
  "query": "What are the main security requirements?",
  "answer": "Based on the documents, the main security requirements are...",
  "sources": [
    "security_policy.docx (Page 12)",
    "guidelines.docx (Page 45)"
  ],
  "confidence": "high",
  "num_documents_used": 5,
  "timestamp": "2025-10-24T10:30:00"
}
```

### Route 2: Keyword Search

Find files containing specific keywords:

```bash
curl -X POST "http://[your-runpod-id].runpod.net:8000/search/keyword" \
  -H "Content-Type: application/json" \
  -d '{
    "keyword": "security",
    "top_k": 10,
    "case_sensitive": false
  }'
```

**Response:**
```json
{
  "keyword": "security",
  "total_files_found": 5,
  "files": [
    {
      "source": "security_policy.docx",
      "keyword": "security",
      "total_occurrences": 147,
      "page_count": 23,
      "pages": [
        {"page_num": 1, "occurrences": 12, "id": "abc123"},
        {"page_num": 2, "occurrences": 8, "id": "def456"}
      ]
    }
  ],
  "timestamp": "2025-10-24T10:31:00"
}
```

### Route 3: Query Specific Documents

Ask questions about specific documents (using IDs from keyword search):

```bash
curl -X POST "http://[your-runpod-id].runpod.net:8000/search/specific" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the authentication policies?",
    "document_ids": ["abc123", "def456", "ghi789"],
    "top_k": 5
  }'
```

**Response:**
```json
{
  "query": "What are the authentication policies?",
  "answer": "The authentication policies require...",
  "sources": [
    "security_policy.docx (Page 1)",
    "security_policy.docx (Page 2)"
  ],
  "confidence": "high",
  "num_documents_used": 3,
  "timestamp": "2025-10-24T10:32:00"
}
```

## 🔄 Typical Workflow

### Example: Multi-Step Research

1. **Find relevant files:**
```bash
POST /search/keyword
{
  "keyword": "authentication",
  "top_k": 10
}
```

2. **Get document IDs from results**
```json
"pages": [
  {"page_num": 5, "occurrences": 15, "id": "doc1_page5"},
  {"page_num": 12, "occurrences": 8, "id": "doc1_page12"}
]
```

3. **Ask follow-up questions:**
```bash
POST /search/specific
{
  "query": "What are the password requirements?",
  "document_ids": ["doc1_page5", "doc1_page12", ...]
}
```

## 🏗️ Project Structure

```
/workspace/rag_project/
├── src/
│   ├── indexer.py           # Page-level document indexer
│   ├── rag_engine.py         # Core RAG logic
│   └── api_server.py         # FastAPI server
├── documents/                # Upload documents here
├── qdrant_storage/           # Vector database storage
├── models/
│   ├── llama-3.1-8b/        # LLM model
│   └── embeddings/           # Embedding model
├── logs/
│   └── qdrant.log           # Qdrant logs
├── setup.sh                  # Setup script
└── README.md                 # This file
```

## 🔧 Configuration

### Indexer Configuration

Edit `src/indexer.py`:

```python
indexer = PageLevelIndexer(
    documents_path="/workspace/rag_project/documents",
    storage_path="/workspace/rag_project/qdrant_storage",
    collection_name="documents",
    embedding_model="/workspace/rag_project/models/embeddings"
)
```

### RAG Engine Configuration

Edit `src/rag_engine.py`:

```python
rag_engine = RAGEngine(
    qdrant_path="/workspace/rag_project/qdrant_storage",
    collection_name="documents",
    embedding_model="/workspace/rag_project/models/embeddings",
    llm_model="/workspace/rag_project/models/llama-3.1-8b"
)
```

## 📊 Performance Tuning

### GPU Memory Usage

Adjust in `src/rag_engine.py`:
```python
self.llm = LLM(
    model=llm_model,
    gpu_memory_utilization=0.8,  # Adjust 0.6-0.9
    max_model_len=4096,
)
```

### Embedding Batch Size

Adjust in `src/indexer.py`:
```python
batch_size = 20  # Lower if OOM errors
```

### Search Parameters

Adjust in API requests:
- `top_k`: Number of documents to retrieve (1-20)
- `score_threshold`: Minimum similarity score (0.0-1.0)

## 🐛 Troubleshooting

### Qdrant Not Starting

```bash
# Check if Qdrant is running
curl http://localhost:6333/collections

# Restart Qdrant
pkill qdrant
qdrant --storage-path /workspace/rag_project/qdrant_storage &
```

### Out of Memory Errors

1. Reduce `gpu_memory_utilization` in `rag_engine.py`
2. Reduce `batch_size` in `indexer.py`
3. Use smaller model (Llama 3.1 8B instead of 70B)

### Slow Indexing

- Indexing 10,000 pages takes ~30-60 minutes on RTX 4090
- Use batch processing (already implemented)
- Monitor GPU usage: `nvidia-smi -l 1`

### API Not Accessible

```bash
# Check if server is running
ps aux | grep api_server

# Check port forwarding in RunPod dashboard
# Ensure port 8000 is exposed
```

## 📈 Capacity

- **Documents**: 10-50 large documents (1000+ pages each)
- **Total Pages**: Up to 50,000 pages
- **Vector DB Size**: ~2-3 GB per 10,000 pages
- **Query Speed**: 1-3 seconds per query
- **Concurrent Users**: 5-10 (limited by GPU)

## 🔐 Security Considerations

- Runs entirely in closed network (no external API calls)
- All data stored locally on RunPod instance
- No telemetry or tracking
- Models downloaded once during setup

## 📝 Development

### Re-index Documents

To re-index after adding/removing documents:

```bash
cd /workspace/rag_project
python src/indexer.py
```

This will recreate the collection and re-index all documents.

### Test Individual Components

```python
# Test indexer
from src.indexer import PageLevelIndexer
indexer = PageLevelIndexer()
indexer.index_documents()

# Test RAG engine
from src.rag_engine import RAGEngine
rag = RAGEngine()
results = rag.semantic_search("test query", top_k=5)
```

## 🤝 Support

For issues or questions:
1. Check logs: `/workspace/rag_project/logs/`
2. Review API docs: `http://[your-runpod-id].runpod.net:8000/docs`
3. Check GPU usage: `nvidia-smi`
4. Verify Qdrant: `curl http://localhost:6333/collections`

## 📄 License

This project is for internal use in closed networks.

## 🎉 Quick Start Checklist

- [ ] Run `setup.sh`
- [ ] Upload documents to `/workspace/rag_project/documents/`
- [ ] Run `python src/indexer.py`
- [ ] Start server: `python src/api_server.py`
- [ ] Test API: Visit `/docs` endpoint
- [ ] Run sample queries

---

**Built for RunPod deployment with ❤️**

