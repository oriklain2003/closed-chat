# Chat-Based Document Search System

A document search system that lets you chat with your documents. Upload .docx files, run indexing, and query them through the API or simple web interface.

## Quick Start

1. Add your .docx files to the `documents/` folder
2. Run the setup script:
   ```bash
   bash run_offline.sh
   ```

That's it. The script starts the vector database (Qdrant), runs the indexer, and starts the API server.

## Manual Setup (Alternative)

If you prefer to run things manually:

1. Start the vector database (Qdrant):
   ```bash
   ./bin/qdrant --storage-path ./qdrant_storage &
   ```

2. Run the indexer:
   ```bash
   python src/indexer.py
   ```

3. Start the API server:
   ```bash
   python src/api_server.py
   ```

## Using the API

The API runs on port 8000. Access it at:
- http://localhost:8000 or http://127.0.0.1:8000
- Or use the server's IP address with port 8000

Swagger documentation is available at:
- http://localhost:8000/docs

### API Endpoints

The API provides three types of requests:

#### 1. Search
General semantic search that finds relevant documents and generates an answer.

Endpoint: `POST /search`

```json
{
  "query": "What are the security requirements?",
  "top_k": 5,
  "score_threshold": 0.5
}
```

#### 2. Keyword Search
Find files containing specific keywords.

Endpoint: `POST /search/keyword`

```json
{
  "keyword": "security",
  "top_k": 10,
  "case_sensitive": false
}
```

#### 3. Question About Specific Documents
Ask questions about documents you've already identified (using document IDs from keyword search results).

Endpoint: `POST /search/specific`

```json
{
  "query": "What are the authentication policies?",
  "document_ids": ["doc_id_1", "doc_id_2"],
  "top_k": 5
}
```

### Tuning Search Results

You can control how many documents to search through with the `top_k` parameter. This is the number of documents the system will retrieve and use to generate answers. Find the right balance:
- Too few: might miss relevant information
- Too many: slower responses and potentially less focused answers

Start with 5-8 and adjust based on your needs.

## Web Interface

There's a simple web UI included. Open `chat_interface.html` in your browser after the API is running. Point it to your API URL (http://localhost:8000 or your server's IP:8000).

## Adding Documents

1. Place .docx files in the `documents/` folder
2. Run the indexer again:
   ```bash
   python src/indexer.py
   ```

The indexer will process all documents in the folder. If you run it again, it recreates the index (existing data is replaced).

## Project Structure

```
plug_and_play/
├── src/                    # Source code
│   ├── indexer.py         # Document indexing
│   ├── rag_engine.py      # Search engine
│   └── api_server.py      # API server
├── documents/             # Put your .docx files here
├── models/                # AI models (embeddings, LLM)
│   ├── embeddings/
│   └── qwen2-7b-instruct/
├── qdrant_storage/        # Vector database storage
├── bin/                   # Executables (qdrant, python installer)
├── wheels/                # Python package wheels (offline install)
├── run_offline.sh         # Main setup script
└── requirements.txt      # Python dependencies
```

## Notes

- The system works offline after initial setup
- All documents are indexed at the page level for better accuracy
- The vector database (Qdrant) must be running before indexing or querying
- Models need to be in the `models/` folder (embeddings and qwen2-7b-instruct)

## Troubleshooting

**API not accessible:**
- Check the server is running: `ps aux | grep api_server`
- Verify port 8000 is available
- Check firewall settings

**Qdrant not starting:**
- Check if already running: `pgrep qdrant`
- Check logs: `cat logs/qdrant.log`
- Make sure `bin/qdrant` is executable: `chmod +x bin/qdrant`

**Indexer fails:**
- Make sure Qdrant is running first
- Check that documents are in the `documents/` folder
- Verify models are in the `models/` folder