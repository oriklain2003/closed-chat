"""
RAG Engine for Document Question Answering
Handles semantic search, keyword search, and LLM-based answering
"""

import gc
from typing import List, Dict

import torch
from langchain_community.embeddings import HuggingFaceEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchAny
from transformers import AutoTokenizer
from vllm import LLM, SamplingParams


class RAGEngine:
    """RAG Engine for document search and question answering"""

    def __init__(
            self,
            qdrant_path: str = "/workspace/rag_project/qdrant_storage",
            collection_name: str = "documents",
            embedding_model: str = "/workspace/rag_project/models/embeddings",
            llm_model: str = "/workspace/rag_project/models/qwen2-7b-instruct"
    ):
        print("🔌 Initializing RAG Engine...")

        # Initialize Qdrant client
        self.client = QdrantClient(path=qdrant_path)
        self.collection_name = collection_name

        # Initialize embedding model
        print("🤖 Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cuda'},
            encode_kwargs={'normalize_embeddings': True}
        )

        # Initialize LLM with optimized settings
        print("🧠 Loading LLM (this may take a few minutes)...")
        self.llm = LLM(
            model=llm_model,
            gpu_memory_utilization=0.72,  # Balanced: enough for model + KV cache, prevents buildup
            max_model_len=3072,  # Reduced from 4096 to free memory for KV cache
            trust_remote_code=True,
            enforce_eager=False,  # Use CUDA graphs for better memory efficiency
            max_num_seqs=1  # Process one sequence at a time to reduce memory
        )

        self.sampling_params = SamplingParams(
            temperature=0.2,  # Lower temperature for more focused answers
            top_p=0.9,
            max_tokens=800,  # Reduced from 1024 to prevent memory spikes
            stop=["<|im_end|>", "<|endoftext|>"]  # Qwen2 stop tokens
        )

        print("✅ RAG Engine initialized!")

    def semantic_search(
            self,
            query: str,
            top_k: int = 5,
            score_threshold: float = 0.5
    ) -> List[Dict]:
        """
        Perform semanticss search and return top documents with reranking
        
        Args:
            query: Search query
            top_k: Number of results to return
            score_threshold: Minimum similarity score
        
        Returns:
            List of matching documents with metadata
        """
        try:
            # Generate query embedding
            query_vector = self.embeddings.embed_query(query)

            # Fetch more candidates for better diversity (2x the requested amount)
            search_limit = min(top_k * 2, 20)

            # Search in Qdrant
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=search_limit,
                score_threshold=max(score_threshold - 0.1, 0.3)  # Lower threshold for initial search
            )

            # Format results
            documents = []
            seen_sources = set()

            for result in results:
                source = result.payload.get('source', 'Unknown')

                # Prioritize diverse sources to get better context coverage
                doc = {
                    'id': result.id,
                    'score': result.score,
                    'source': source,
                    'page_num': result.payload.get('page_num', 0),
                    'text': result.payload.get('text', ''),
                    'word_count': result.payload.get('word_count', 0)
                }

                # Boost score for first occurrence of each source
                if source not in seen_sources:
                    doc['score'] = doc['score'] * 1.1  # 10% boost for source diversity
                    seen_sources.add(source)

                documents.append(doc)

            # Re-sort by adjusted scores and filter by original threshold
            documents = sorted(documents, key=lambda x: x['score'], reverse=True)
            documents = [d for d in documents if d['score'] >= score_threshold]

            # Return top_k results
            return documents[:top_k]

        except Exception as e:
            print(f"❌ Error in semantic search: {e}")
            return []

    def keyword_search(
            self,
            keyword: str,
            top_k: int = 10,
            case_sensitive: bool = False
    ) -> List[Dict]:
        """
        Search documents by keyword and rank by frequency
        
        Args:
            keyword: Keyword to search for
            top_k: Number of files to return
            case_sensitive: Whether to do case-sensitive search
        
        Returns:
            List of files ranked by keyword frequency
        """
        try:
            # Get all documents from Qdrant
            # We'll scroll through all documents
            all_results = []
            offset = None

            while True:
                results, next_offset = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=100,
                    offset=offset,
                    with_payload=True,
                    with_vectors=False
                )

                all_results.extend(results)

                if next_offset is None:
                    break
                offset = next_offset

            # Count keyword occurrences per file
            file_stats = {}

            for result in all_results:
                text = result.payload.get('text', '')
                source = result.payload.get('source', 'Unknown')
                page_num = result.payload.get('page_num', 0)

                # Count keyword occurrences
                if case_sensitive:
                    count = text.count(keyword)
                else:
                    count = text.lower().count(keyword.lower())

                if count > 0:
                    if source not in file_stats:
                        file_stats[source] = {
                            'source': source,
                            'keyword': keyword,
                            'total_occurrences': 0,
                            'page_count': 0,
                            'pages': []
                        }

                    file_stats[source]['total_occurrences'] += count
                    file_stats[source]['page_count'] += 1
                    file_stats[source]['pages'].append({
                        'page_num': page_num,
                        'occurrences': count,
                        'id': result.id
                    })

            # Sort by total occurrences
            ranked_files = sorted(
                file_stats.values(),
                key=lambda x: x['total_occurrences'],
                reverse=True
            )

            return ranked_files[:top_k]

        except Exception as e:
            print(f"❌ Error in keyword search: {e}")
            return []

    def answer_question(
            self,
            query: str,
            documents: List[Dict],
            max_context_tokens: int = 2000  # changed to token limit
    ) -> Dict:
        """
        Answer a question using retrieved documents and LLM, with improved handling.

        Args:
            query: User question
            documents: Retrieved documents
            max_context_tokens: Maximum context length in tokens

        Returns:
            Answer with sources and confidence
        """
        try:
            if not documents:
                return {
                    'answer': "I couldn't find relevant information to answer your question.",
                    'sources': [],
                    'confidence': 'low',
                    'num_documents_used': 0
                }

            # Tokenizer for Qwen2-7B
            tokenizer = AutoTokenizer.from_pretrained("/workspace/rag_project/models/qwen2-7b-instruct")

            # Build context using tokens
            context_parts = []
            current_tokens = 0
            sources = []

            for doc in documents:
                source = doc.get('source', 'Unknown')
                page_num = doc.get('page_num', 0)
                text = doc.get('text', '')

                doc_text = f"[{source}, Page {page_num}]\n{text}\n\n"
                token_count = len(tokenizer.encode(doc_text))

                if current_tokens + token_count <= max_context_tokens:
                    context_parts.append(doc_text)
                    current_tokens += token_count
                    sources.append(f"{source} (Page {page_num})")
                else:
                    # Add truncated version if space left
                    remaining_tokens = max_context_tokens - current_tokens
                    if remaining_tokens > 10:  # small buffer
                        truncated_text = tokenizer.decode(tokenizer.encode(doc_text)[:remaining_tokens])
                        context_parts.append(truncated_text)
                        current_tokens = max_context_tokens
                        sources.append(f"{source} (Page {page_num})")
                    break

            context = "".join(context_parts)

            # Prompt with structured answer and source citation
            prompt = f"""<|im_start|>system
    You will answer only in Hebrew  
    Use the documents to provide a clear, concise summary in your own words.   
    Do not copy paragraphs verbatim unless quoting for clarity.
    Provide your answer in a structured format: 
    1. Summary: 
    2. Relevant clauses: 
    3. Conditions (if any): 
    If information is missing from the documents, say so.

    After answering, optionally rate your confidence: high, medium, or low.<|im_end|>
    <|im_start|>user
    Context Documents:
    {context}

    Question: {query}

    Please provide a clear and accurate answer based on the documents above.<|im_end|>
    <|im_start|>assistant
    """

            # Generate answer
            outputs = self.llm.generate([prompt], self.sampling_params)
            answer = outputs[0].outputs[0].text.strip()

            # Clean up to prevent VRAM buildup
            del outputs
            del prompt
            del context
            gc.collect()
            torch.cuda.empty_cache()

            # Determine confidence based on document scores (optional fallback)
            avg_score = sum(doc.get('score', 0) for doc in documents) / len(documents)
            if avg_score > 0.8:
                confidence = 'high'
            elif avg_score > 0.6:
                confidence = 'medium'
            else:
                confidence = 'low'

            return {
                'answer': answer,
                'sources': sources,
                'confidence': confidence,
                'num_documents_used': len(context_parts)
            }

        except Exception as e:
            print(f"❌ Error generating answer: {e}")
            gc.collect()
            torch.cuda.empty_cache()
            return {
                'answer': f"Error generating answer: {str(e)}",
                'sources': [],
                'confidence': 'error',
                'num_documents_used': 0
            }

    def query_specific_documents(
            self,
            query: str,
            document_ids: List[str],
            top_k: int = 5
    ) -> List[Dict]:
        """
        Search within specific documents by their IDs
        
        Args:
            query: Search query
            document_ids: List of document IDs to search within
            top_k: Number of results to return
        
        Returns:
            List of matching documents
        """
        try:
            # Generate query embedding
            query_vector = self.embeddings.embed_query(query)

            # Search more documents initially for better results
            search_limit = min(top_k * 2, 15)

            # Search with ID filter
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=search_limit,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="id",
                            match=MatchAny(any=document_ids)
                        )
                    ]
                ),
                score_threshold=0.3  # Lower threshold for specific document queries
            )

            # Format results
            documents = []
            for result in results:
                documents.append({
                    'id': result.id,
                    'score': result.score,
                    'source': result.payload.get('source', 'Unknown'),
                    'page_num': result.payload.get('page_num', 0),
                    'text': result.payload.get('text', ''),
                    'word_count': result.payload.get('word_count', 0)
                })

            # Return top_k results
            return documents[:top_k]

        except Exception as e:
            print(f"❌ Error querying specific documents: {e}")
            return []

    def get_collection_stats(self) -> Dict:
        """Get statistics about the indexed collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'total_pages': info.points_count,
                'vector_size': info.config.params.vectors.size,
            }
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}
