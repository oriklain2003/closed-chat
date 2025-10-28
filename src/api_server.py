"""
FastAPI Server for RAG System
Provides three main routes:
1. /search - Semantic search with LLM answer
2. /search/keyword - Keyword-based file search
3. /search/specific - Query specific documents by ID
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uvicorn
from datetime import datetime

from rag_engine import RAGEngine


# Pydantic models for API requests/responses
class SearchRequest(BaseModel):
    query: str = Field(..., description="The search query or question")
    top_k: int = Field(8, description="Number of documents to retrieve", ge=1, le=20)
    score_threshold: float = Field(0.4, description="Minimum similarity score", ge=0.0, le=1.0)


class SearchResponse(BaseModel):
    query: str
    answer: str
    sources: List[str]
    document_ids: List[str]
    confidence: str
    num_documents_used: int
    timestamp: str


class KeywordSearchRequest(BaseModel):
    keyword: str = Field(..., description="Keyword to search for")
    top_k: int = Field(10, description="Number of files to return", ge=1, le=50)
    case_sensitive: bool = Field(False, description="Whether search is case-sensitive")


class FileMatch(BaseModel):
    source: str
    keyword: str
    total_occurrences: int
    page_count: int
    pages: List[Dict]


class KeywordSearchResponse(BaseModel):
    keyword: str
    total_files_found: int
    files: List[FileMatch]
    timestamp: str


class SpecificDocumentRequest(BaseModel):
    query: str = Field(..., description="The question to ask about the documents")
    document_ids: List[str] = Field(..., description="List of document IDs to search within")
    top_k: int = Field(5, description="Number of results to return", ge=1, le=20)


class SpecificDocumentResponse(BaseModel):
    query: str
    answer: str
    sources: List[str]
    document_ids: List[str]
    confidence: str
    num_documents_used: int
    timestamp: str


class HealthResponse(BaseModel):
    status: str
    total_pages_indexed: int
    vector_size: int
    timestamp: str


# Initialize FastAPI app
app = FastAPI(
    title="RAG System API",
    description="Multi-language document search and question answering system",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global RAG engine instance
rag_engine: Optional[RAGEngine] = None


@app.on_event("startup")
async def startup_event():
    """Initialize RAG engine on startup"""
    global rag_engine
    print("🚀 Starting RAG API Server...")
    try:
        rag_engine = RAGEngine()
        print("✅ RAG Engine ready!")
    except Exception as e:
        print(f"❌ Failed to initialize RAG engine: {e}")
        raise


@app.get("/", response_model=Dict)
async def root():
    """Root endpoint with API information"""
    return {
        "message": "RAG System API",
        "version": "1.0.0",
        "endpoints": {
            "search": "/search - Semantic search with LLM answer",
            "keyword_search": "/search/keyword - Find files by keyword",
            "specific_search": "/search/specific - Query specific documents",
            "health": "/health - System health check",
            "docs": "/docs - Interactive API documentation"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    Returns system status and collection statistics
    """
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        stats = rag_engine.get_collection_stats()
        return HealthResponse(
            status="healthy",
            total_pages_indexed=stats.get('total_pages', 0),
            vector_size=stats.get('vector_size', 0),
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


@app.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Route 1: Semantic Search in Documents
    
    Finds the top X documents that can answer the question,
    then uses LLM to generate an answer based on those documents.
    
    Example:
    ```json
    {
        "query": "What are the main security requirements?",
        "top_k": 5,
        "score_threshold": 0.5
    }
    ```
    """
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        # Perform semantic search
        documents = rag_engine.semantic_search(
            query=request.query,
            top_k=request.top_k,
            score_threshold=request.score_threshold
        )
        print(documents)
        if not documents:
            return SearchResponse(
                query=request.query,
                answer="No relevant documents found for your query.",
                sources=[],
                document_ids=[],
                confidence="low",
                num_documents_used=0,
                timestamp=datetime.now().isoformat()
            )
        
        # Generate answer using LLM
        result = rag_engine.answer_question(
            query=request.query,
            documents=documents
        )
        
        # Extract document IDs for follow-up queries
        doc_ids = [doc['id'] for doc in documents]
        
        return SearchResponse(
            query=request.query,
            answer=result['answer'],
            sources=result['sources'],
            document_ids=doc_ids,
            confidence=result['confidence'],
            num_documents_used=result['num_documents_used'],
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post("/search/keyword", response_model=KeywordSearchResponse)
async def search_by_keyword(request: KeywordSearchRequest):
    """
    Route 2: Search Files by Keyword
    
    Returns files that contain the keyword,
    ranked by keyword occurrence count.
    
    Example:
    ```json
    {
        "keyword": "security",
        "top_k": 10,
        "case_sensitive": false
    }
    ```
    
    Returns:
    - List of files containing the keyword
    - Total occurrences per file
    - Page numbers where keyword appears
    - Document IDs for follow-up queries
    """
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        # Perform keyword search
        results = rag_engine.keyword_search(
            keyword=request.keyword,
            top_k=request.top_k,
            case_sensitive=request.case_sensitive
        )
        
        return KeywordSearchResponse(
            keyword=request.keyword,
            total_files_found=len(results),
            files=[FileMatch(**file) for file in results],
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Keyword search failed: {str(e)}")


@app.post("/search/specific", response_model=SpecificDocumentResponse)
async def search_specific_documents(request: SpecificDocumentRequest):
    """
    Route 3: Ask About Specific Files
    
    Query specific documents by theirsss IDs (obtained from keyword search).
    Applies the same semantic search + LLM logic as /search,
    but limited to the specified documents.
    
    Example workflow:
    1. Use /search/keyword to find files: "security"
    2. Get document IDs from pages array
    3. Use /search/specific to ask: "What are the security policies?"
       with the obtained document IDs
    
    Example:
    ```json
    {
        "query": "What are the main policies?",
        "document_ids": ["abc123", "def456", "ghi789"],
        "top_k": 5
    }
    ```
    """
    if rag_engine is None:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        if not request.document_ids:
            raise HTTPException(status_code=400, detail="document_ids cannot be empty")
        
        # Search within specific documents
        documents = rag_engine.query_specific_documents(
            query=request.query,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        if not documents:
            return SpecificDocumentResponse(
                query=request.query,
                answer="No relevant information found in the specified documents.",
                sources=[],
                document_ids=[],
                confidence="low",
                num_documents_used=0,
                timestamp=datetime.now().isoformat()
            )
        
        # Generate answer using LLM
        result = rag_engine.answer_question(
            query=request.query,
            documents=documents
        )
        
        # Extract document IDs for further follow-up queries
        doc_ids = [doc['id'] for doc in documents]
        
        return SpecificDocumentResponse(
            query=request.query,
            answer=result['answer'],
            sources=result['sources'],
            document_ids=doc_ids,
            confidence=result['confidence'],
            num_documents_used=result['num_documents_used'],
            timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Specific document search failed: {str(e)}")


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 RAG System API Server")
    print("=" * 60)
    print()
    print("📡 Starting server on http://0.0.0.0:8000")
    print("📚 API Documentation: http://0.0.0.0:8000/docs")
    print("klaiwni")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )

