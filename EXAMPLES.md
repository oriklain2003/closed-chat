# API Usage Examples

Complete guide with real-world examples for using your RAG system.

## 🎯 Overview

Your RAG system provides 3 main routes:
1. **Semantic Search** (`/search`) - AI-powered document search with answers
2. **Keyword Search** (`/search/keyword`) - Find files by keyword frequency
3. **Specific Document Search** (`/search/specific`) - Query targeted documents

## 📡 Base URL

Replace `[your-runpod-id]` with your actual RunPod instance ID:
```
http://[your-runpod-id].runpod.net:8000
```

For local testing:
```
http://localhost:8000
```

## 🔍 Route 1: Semantic Search

Find answers to questions using AI-powered semantic search.

### Example 1: Simple Question

**Question**: "What are the security requirements?"

**Request:**
```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the security requirements?",
    "top_k": 5,
    "score_threshold": 0.5
  }'
```

**Response:**
```json
{
  "query": "What are the security requirements?",
  "answer": "Based on the security policy document, the main requirements include: 1) Multi-factor authentication for all users, 2) Encryption of data at rest and in transit, 3) Regular security audits, 4) Password complexity requirements, and 5) Access control based on principle of least privilege.",
  "sources": [
    "security_policy.docx (Page 12)",
    "security_policy.docx (Page 15)",
    "compliance_guide.docx (Page 8)"
  ],
  "confidence": "high",
  "num_documents_used": 3,
  "timestamp": "2025-10-24T10:30:00"
}
```

### Example 2: Multi-Language Query (French)

**Question**: "Quelles sont les exigences de sécurité?"

**Request:**
```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Quelles sont les exigences de sécurité?",
    "top_k": 5,
    "score_threshold": 0.5
  }'
```

**Note**: The system supports English, French, and Hebrew queries.

### Example 3: Adjusting Parameters

**High Precision** (fewer, more relevant results):
```json
{
  "query": "password requirements",
  "top_k": 3,
  "score_threshold": 0.8
}
```

**High Recall** (more results, possibly less relevant):
```json
{
  "query": "password requirements",
  "top_k": 10,
  "score_threshold": 0.3
}
```

### Example 4: Using Python

```python
import requests

url = "http://localhost:8000/search"
payload = {
    "query": "What is the data retention policy?",
    "top_k": 5,
    "score_threshold": 0.5
}

response = requests.post(url, json=payload)
result = response.json()

print(f"Answer: {result['answer']}")
print(f"Sources: {', '.join(result['sources'])}")
print(f"Confidence: {result['confidence']}")
```

## 🔎 Route 2: Keyword Search

Find files containing specific keywords, ranked by frequency.

### Example 1: Find Files About "Authentication"

**Request:**
```bash
curl -X POST "http://localhost:8000/search/keyword" \
  -H "Content-Type: application/json" \
  -d '{
    "keyword": "authentication",
    "top_k": 10,
    "case_sensitive": false
  }'
```

**Response:**
```json
{
  "keyword": "authentication",
  "total_files_found": 5,
  "files": [
    {
      "source": "security_policy.docx",
      "keyword": "authentication",
      "total_occurrences": 147,
      "page_count": 23,
      "pages": [
        {
          "page_num": 1,
          "occurrences": 12,
          "id": "abc123def456"
        },
        {
          "page_num": 2,
          "occurrences": 8,
          "id": "def456ghi789"
        },
        {
          "page_num": 5,
          "occurrences": 15,
          "id": "ghi789jkl012"
        }
      ]
    },
    {
      "source": "user_guide.docx",
      "keyword": "authentication",
      "total_occurrences": 45,
      "page_count": 8,
      "pages": [...]
    }
  ],
  "timestamp": "2025-10-24T10:31:00"
}
```

### Example 2: Case-Sensitive Search

**Request:**
```json
{
  "keyword": "API",
  "top_k": 10,
  "case_sensitive": true
}
```

This will only match "API", not "api" or "Api".

### Example 3: Using Results

```python
import requests

# Find files about "encryption"
url = "http://localhost:8000/search/keyword"
payload = {
    "keyword": "encryption",
    "top_k": 10,
    "case_sensitive": False
}

response = requests.post(url, json=payload)
result = response.json()

# Print ranked files
print(f"Found {result['total_files_found']} files about '{result['keyword']}':\n")

for i, file in enumerate(result['files'], 1):
    print(f"{i}. {file['source']}")
    print(f"   Total occurrences: {file['total_occurrences']}")
    print(f"   Found on {file['page_count']} pages")
    print(f"   Top pages: {', '.join([str(p['page_num']) for p in file['pages'][:3]])}")
    print()

# Collect document IDs for follow-up query
doc_ids = []
for file in result['files'][:2]:  # Top 2 files
    for page in file['pages'][:5]:  # Top 5 pages from each
        doc_ids.append(page['id'])

print(f"Collected {len(doc_ids)} document IDs for follow-up query")
```

## 🎯 Route 3: Query Specific Documents

Ask questions about specific documents identified via keyword search.

### Example 1: Two-Step Research

**Step 1: Find relevant files**
```bash
curl -X POST "http://localhost:8000/search/keyword" \
  -H "Content-Type: application/json" \
  -d '{
    "keyword": "password",
    "top_k": 5,
    "case_sensitive": false
  }'
```

**Step 2: Collect document IDs from response**
```json
{
  "files": [
    {
      "pages": [
        {"page_num": 1, "id": "abc123"},
        {"page_num": 2, "id": "def456"},
        {"page_num": 5, "id": "ghi789"}
      ]
    }
  ]
}
```

**Step 3: Ask specific question about those documents**
```bash
curl -X POST "http://localhost:8000/search/specific" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the password complexity requirements?",
    "document_ids": ["abc123", "def456", "ghi789"],
    "top_k": 5
  }'
```

**Response:**
```json
{
  "query": "What are the password complexity requirements?",
  "answer": "Passwords must be at least 12 characters long, contain uppercase and lowercase letters, numbers, and special characters. They must not contain dictionary words or personal information. Passwords expire every 90 days.",
  "sources": [
    "security_policy.docx (Page 1)",
    "security_policy.docx (Page 2)"
  ],
  "confidence": "high",
  "num_documents_used": 2,
  "timestamp": "2025-10-24T10:32:00"
}
```

### Example 2: Complete Python Workflow

```python
import requests

BASE_URL = "http://localhost:8000"

# Step 1: Find files about "compliance"
print("Step 1: Finding files about 'compliance'...")
response = requests.post(
    f"{BASE_URL}/search/keyword",
    json={"keyword": "compliance", "top_k": 10}
)
keyword_results = response.json()

print(f"Found {keyword_results['total_files_found']} files")

# Step 2: Collect document IDs
doc_ids = []
for file in keyword_results['files'][:3]:  # Top 3 files
    for page in file['pages'][:10]:  # Up to 10 pages per file
        doc_ids.append(page['id'])

print(f"Collected {len(doc_ids)} document IDs")

# Step 3: Ask targeted questions
questions = [
    "What are the compliance requirements?",
    "Who is responsible for compliance?",
    "What are the penalties for non-compliance?"
]

for question in questions:
    print(f"\nQuestion: {question}")
    
    response = requests.post(
        f"{BASE_URL}/search/specific",
        json={
            "query": question,
            "document_ids": doc_ids,
            "top_k": 5
        }
    )
    
    result = response.json()
    print(f"Answer: {result['answer']}")
    print(f"Confidence: {result['confidence']}")
    print(f"Sources: {', '.join(result['sources'])}")
```

## 🔄 Real-World Workflows

### Workflow 1: Research Specific Topic

**Goal**: Learn everything about "data retention"

```python
import requests

BASE_URL = "http://localhost:8000"

# 1. Find all files mentioning "data retention"
keyword_response = requests.post(
    f"{BASE_URL}/search/keyword",
    json={"keyword": "data retention", "top_k": 10}
)

# 2. Get overview from semantic search
overview_response = requests.post(
    f"{BASE_URL}/search",
    json={"query": "What is the data retention policy?", "top_k": 10}
)

print("Overview:", overview_response.json()['answer'])

# 3. Collect IDs from keyword search
doc_ids = []
for file in keyword_response.json()['files']:
    for page in file['pages']:
        doc_ids.append(page['id'])

# 4. Ask detailed follow-up questions
questions = [
    "How long is data retained?",
    "What types of data are subject to retention?",
    "Are there exceptions to the retention policy?"
]

for q in questions:
    response = requests.post(
        f"{BASE_URL}/search/specific",
        json={"query": q, "document_ids": doc_ids, "top_k": 5}
    )
    print(f"\nQ: {q}")
    print(f"A: {response.json()['answer']}")
```

### Workflow 2: Compare Information Across Documents

**Goal**: Compare security policies across different documents

```python
import requests

BASE_URL = "http://localhost:8000"

# Find files about "security policy"
keyword_response = requests.post(
    f"{BASE_URL}/search/keyword",
    json={"keyword": "security policy", "top_k": 5}
)

files = keyword_response.json()['files']

# For each file, get security requirements
for file in files:
    # Get document IDs for this file
    doc_ids = [page['id'] for page in file['pages']]
    
    # Ask about security requirements
    response = requests.post(
        f"{BASE_URL}/search/specific",
        json={
            "query": "What are the key security requirements?",
            "document_ids": doc_ids[:20],  # Limit to first 20 pages
            "top_k": 5
        }
    )
    
    print(f"\n{'='*60}")
    print(f"File: {file['source']}")
    print(f"{'='*60}")
    print(response.json()['answer'])
```

### Workflow 3: Audit Trail

**Goal**: Find all mentions of specific person or entity

```python
import requests

BASE_URL = "http://localhost:8000"

entity = "John Smith"

# Find all mentions
response = requests.post(
    f"{BASE_URL}/search/keyword",
    json={"keyword": entity, "top_k": 50, "case_sensitive": True}
)

result = response.json()

print(f"Audit Trail for: {entity}")
print(f"Found in {result['total_files_found']} files")
print(f"Total mentions: {sum(f['total_occurrences'] for f in result['files'])}")

for file in result['files']:
    print(f"\nFile: {file['source']}")
    print(f"Mentions: {file['total_occurrences']}")
    print(f"Pages: {', '.join([str(p['page_num']) for p in file['pages']])}")
```

## 🐍 Python Client Class

Reusable client class for easier integration:

```python
import requests
from typing import List, Dict, Optional

class RAGClient:
    """Client for RAG System API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
    
    def health(self) -> Dict:
        """Check system health"""
        response = requests.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.5
    ) -> Dict:
        """Semantic search with LLM answer"""
        response = requests.post(
            f"{self.base_url}/search",
            json={
                "query": query,
                "top_k": top_k,
                "score_threshold": score_threshold
            }
        )
        response.raise_for_status()
        return response.json()
    
    def keyword_search(
        self,
        keyword: str,
        top_k: int = 10,
        case_sensitive: bool = False
    ) -> Dict:
        """Keyword-based file search"""
        response = requests.post(
            f"{self.base_url}/search/keyword",
            json={
                "keyword": keyword,
                "top_k": top_k,
                "case_sensitive": case_sensitive
            }
        )
        response.raise_for_status()
        return response.json()
    
    def search_specific(
        self,
        query: str,
        document_ids: List[str],
        top_k: int = 5
    ) -> Dict:
        """Query specific documents"""
        response = requests.post(
            f"{self.base_url}/search/specific",
            json={
                "query": query,
                "document_ids": document_ids,
                "top_k": top_k
            }
        )
        response.raise_for_status()
        return response.json()
    
    def research_topic(self, topic: str) -> Dict:
        """
        Complete research workflow:
        1. Find files about topic
        2. Get overview
        3. Return both results
        """
        # Keyword search
        keyword_result = self.keyword_search(topic, top_k=10)
        
        # Semantic search
        search_result = self.search(
            f"What information is available about {topic}?",
            top_k=10
        )
        
        # Collect document IDs
        doc_ids = []
        for file in keyword_result['files']:
            for page in file['pages'][:10]:
                doc_ids.append(page['id'])
        
        return {
            'overview': search_result,
            'files_found': keyword_result,
            'document_ids': doc_ids
        }

# Usage
if __name__ == "__main__":
    client = RAGClient("http://localhost:8000")
    
    # Check health
    health = client.health()
    print(f"System Status: {health['status']}")
    
    # Simple search
    result = client.search("What are the security policies?")
    print(f"Answer: {result['answer']}")
    
    # Research workflow
    research = client.research_topic("encryption")
    print(f"Overview: {research['overview']['answer']}")
    print(f"Found in {research['files_found']['total_files_found']} files")
```

## 🌐 JavaScript/Node.js Example

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:8000';

// Semantic search
async function search(query, topK = 5) {
  const response = await axios.post(`${BASE_URL}/search`, {
    query: query,
    top_k: topK,
    score_threshold: 0.5
  });
  return response.data;
}

// Keyword search
async function keywordSearch(keyword, topK = 10) {
  const response = await axios.post(`${BASE_URL}/search/keyword`, {
    keyword: keyword,
    top_k: topK,
    case_sensitive: false
  });
  return response.data;
}

// Specific document search
async function searchSpecific(query, documentIds, topK = 5) {
  const response = await axios.post(`${BASE_URL}/search/specific`, {
    query: query,
    document_ids: documentIds,
    top_k: topK
  });
  return response.data;
}

// Complete workflow
async function researchTopic(topic) {
  // Find files
  const keywordResults = await keywordSearch(topic, 10);
  console.log(`Found ${keywordResults.total_files_found} files about '${topic}'`);
  
  // Get document IDs
  const docIds = [];
  for (const file of keywordResults.files) {
    for (const page of file.pages.slice(0, 10)) {
      docIds.push(page.id);
    }
  }
  
  // Ask detailed question
  const answer = await searchSpecific(
    `What are the main points about ${topic}?`,
    docIds,
    5
  );
  
  console.log(`Answer: ${answer.answer}`);
  console.log(`Confidence: ${answer.confidence}`);
}

// Run
researchTopic('security').catch(console.error);
```

## 📱 Interactive API Docs

Visit the built-in Swagger UI for interactive testing:
```
http://[your-runpod-id].runpod.net:8000/docs
```

Features:
- Try all endpoints interactively
- See request/response schemas
- Copy curl commands
- Test with different parameters

## 🎓 Best Practices

### 1. Start with Keyword Search
For exploration, start with keyword search to identify relevant files.

### 2. Use Semantic Search for Answers
When you know what you're looking for, use semantic search directly.

### 3. Combine Both Methods
Use keyword search to find files, then semantic search on those files for best results.

### 4. Adjust Parameters
- **Low confidence?** Increase `top_k` or decrease `score_threshold`
- **Too many results?** Decrease `top_k` or increase `score_threshold`

### 5. Be Specific
More specific queries yield better results:
- ❌ "security"
- ✅ "What are the password requirements in the security policy?"

---

**Need more examples?** Check the `/docs` endpoint or contact support.

