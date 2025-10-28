"""
Page-Level Document Indexing for RunPod
Indexes each page as a separate document in Qdrant
Supports English, French, and Hebrew
"""

import os
from pathlib import Path
from typing import List, Dict
from tqdm import tqdm
import hashlib
from docx import Document as DocxDocument

from langchain_community.embeddings import HuggingFaceEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct


class PageLevelIndexer:
    """Index documents at the page level"""
    
    def __init__(
        self,
        documents_path: str = "/workspace/rag_project/documents",
        storage_path: str = "/workspace/rag_project/qdrant_storage",
        collection_name: str = "documents",
        embedding_model: str = "/workspace/rag_project/models/embeddings"
    ):
        self.documents_path = Path(documents_path)
        self.collection_name = collection_name
        
        print("🔌 Initializing embedded Qdrant...")
        self.client = QdrantClient(path=storage_path)
        
        print("🤖 Loading multilingual embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cuda'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Test embedding
        test_vec = self.embeddings.embed_query("test")
        self.vector_size = len(test_vec)
        print(f"✅ Embedding dimension: {self.vector_size}")
        
        self._init_collection()
        
    def _init_collection(self):
        """Initialize or recreate collection"""
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)
            
            if exists:
                print(f"⚠️  Collection '{self.collection_name}' exists. Recreating...")
                self.client.delete_collection(self.collection_name)
            
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE
                )
            )
            print(f"✅ Collection '{self.collection_name}' created")
            
        except Exception as e:
            print(f"❌ Error initializing collection: {e}")
            raise
    
    def extract_pages_from_docx(self, file_path: Path) -> List[Dict]:
        """Extract pages from DOCX file"""
        try:
            doc = DocxDocument(str(file_path))
            pages = []
            current_page = []
            current_page_num = 1
            
            # DOCX doesn't have explicit page breaks, so we use heuristics
            # Split on page breaks or every ~500 words (rough estimate)
            word_count = 0
            MAX_WORDS_PER_PAGE = 500
            
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                
                # # Check for page break
                # if '\f' in text or '\x0c' in text:
                #     if current_page:
                #         pages.append({
                #             'page_num': current_page_num,
                #             'content': '\n'.join(current_page),
                #             'source': file_path.name
                #         })
                #         current_page_num += 1
                #         current_page = []
                #         word_count = 0
                #     continue
                
                current_page.append(text)
                word_count += len(text.split())
                
                # Split by word count approximation
                if word_count >= MAX_WORDS_PER_PAGE:
                    pages.append({
                        'page_num': current_page_num,
                        'content': '\n'.join(current_page),
                        'source': file_path.name
                    })
                    current_page_num += 1
                    current_page = []
                    word_count = 0
            
            # Add remaining content
            if current_page:
                pages.append({
                    'page_num': current_page_num,
                    'content': '\n'.join(current_page),
                    'source': file_path.name
                })
            
            return pages
            
        except Exception as e:
            print(f"❌ Error extracting pages from {file_path.name}: {e}")
            return []
    

    def index_documents(self):
        """Main indexing function"""
        if not self.documents_path.exists():
            print(f"❌ Documents path not found: {self.documents_path}")
            print(f"💡 Create it with: mkdir -p {self.documents_path}")
            return
        
        # Find all supported files
        docx_files = list(self.documents_path.rglob('*.docx'))
        all_files = docx_files
        
        if not all_files:
            print(f"💡 Add documents and try again!")
            return
        
        print(f"\n📚 Found {len(all_files)} documents to index")
        print(f"   - {len(docx_files)} DOCX files")

        total_pages = 0
        batch_size = 20  # Batch size for embedding
        current_batch = []
        
        for file_path in tqdm(all_files, desc="Processing documents"):
            # Extract pages based on file type
            if file_path.suffix.lower() == '.docx':
                pages = self.extract_pages_from_docx(file_path)
            else:
                continue
            
            if not pages:
                print(f"⚠️  No pages extracted from {file_path.name}")
                continue
            
            print(f"   📄 {file_path.name}: {len(pages)} pages")
            
            for page in pages:
                # Create unique ID for each page
                page_id = hashlib.md5(
                    f"{page['source']}_{page['page_num']}".encode()
                ).hexdigest()
                
                # Store full text for keyword search
                metadata = {
                    'source': page['source'],
                    'page_num': page['page_num'],
                    'text': page['content'],
                    'word_count': len(page['content'].split())
                }
                
                current_batch.append({
                    'id': page_id,
                    'text': page['content'],
                    'metadata': metadata
                })
                
                # Upload batch when ready
                if len(current_batch) >= batch_size:
                    self._upload_batch(current_batch)
                    total_pages += len(current_batch)
                    current_batch = []
        
        # Upload remaining pages
        if current_batch:
            self._upload_batch(current_batch)
            total_pages += len(current_batch)
        
        print(f"\n✅ Indexing complete!")
        print(f"   Documents processed: {len(all_files)}")
        print(f"   Total pages indexed: {total_pages}")
        print(f"   Average pages per document: {total_pages / len(all_files):.1f}")
    
    def _upload_batch(self, batch: List[dict]):
        """Upload batch ssto ssQdrant with embeddings"""
        try:
            texts = [item['text'] for item in batch]
            vectors = self.embeddings.embed_documents(texts)
            
            points = [
                PointStruct(
                    id=item['id'],
                    vector=vector,
                    payload=item['metadata']
                )
                for item, vector in zip(batch, vectors)
            ]
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
        except Exception as e:
            print(f"❌ Error uploading batch: {e}")
            raise
    
    def get_stats(self):
        """Get collection statistics"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'total_pages': info.points_count,
                'vector_size': info.config.params.vectors.size,
            }
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return None


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Page-Level Document Indexer for RunPod RAG System")
    print("=" * 60)
    print()
    
    # Initialize indexer
    indexer = PageLevelIndexer()
    
    # Run indexing
    indexer.index_documents()
    
    # Show stats
    stats = indexer.get_stats()
    if stats:
        print(f"\n📊 Collection Statistics:")
        print(f"   Total pages indexed: {stats['total_pages']}")
        print(f"   Vector dimension: {stats['vector_size']}")
    
    print("\n✅ Ready for queries! Start the API server next.")
    print("   Run: python src/api_server.py")

