"""
Vector Store implementation using ChromaDB for CultureLens RAG system
"""

import chromadb
from typing import List, Dict, Optional
import hashlib
from pathlib import Path

from rag.document_loader import Document, load_literature_corpus


class VectorStore:
    """
    Vector store for semantic search over Chinese literature documents
    Uses ChromaDB for vector storage and retrieval
    """
    
    def __init__(self, collection_name: str = "culturelens_literature", persist_directory: Optional[str] = None):
        """Initialize vector store."""
        if persist_directory is None:
            # Default to data/chroma_db
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent
            persist_directory = str(project_root / "data" / "chroma_db")
        
        # Initialize ChromaDB client (use PersistentClient for data persistence)
        persist_path = Path(persist_directory)
        persist_path.mkdir(parents=True, exist_ok=True)
        
        try:
            self.client = chromadb.PersistentClient(path=str(persist_path))
        except TypeError:
            # Fallback to ephemeral client if PersistentClient not available
            self.client = chromadb.Client()
            print("Warning: Using ephemeral ChromaDB client (data won't persist)")
        
        self.collection_name = collection_name
        self.collection = None
        self._initialize_collection()
    
    def _initialize_collection(self):
        """Initialize or get existing collection"""
        try:
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Chinese classical literature and cultural knowledge"}
            )
            print(f"Collection ready: {self.collection_name} ({self.collection.count()} docs)")
        except Exception as e:
            print(f"Error initializing collection: {e}")
            # Last resort fallback
            self.collection = self.client.get_or_create_collection(name=self.collection_name)
    
    def add_documents(self, documents: List[Document]):
        """Add documents to vector store."""
        if not documents:
            print("No documents to add")
            return
        
        # Prepare data for ChromaDB
        ids = []
        texts = []
        metadatas = []
        
        for i, doc in enumerate(documents):
            # Create unique ID based on content hash
            doc_id = self._generate_doc_id(doc.page_content, doc.metadata)
            
            ids.append(doc_id)
            texts.append(doc.page_content)
            metadatas.append(doc.metadata)
        
        # Add to collection (upsert to handle restarts gracefully)
        try:
            self.collection.upsert(
                ids=ids,
                documents=texts,
                metadatas=metadatas
            )
            print(f"Added {len(documents)} documents to vector store")
        except Exception as e:
            print(f"Error adding documents: {e}")
    
    def _generate_doc_id(self, content: str, metadata: Dict) -> str:
        """Generate unique document ID based on content and metadata"""
        # Use hash of content + source
        source = metadata.get("source", "unknown")
        chunk_id = metadata.get("chunk_id", "0")
        id_string = f"{source}_{chunk_id}_{content}"
        return hashlib.md5(id_string.encode()).hexdigest()
    
    def search(self, query: str, n_results: int = 5, filter_metadata: Optional[Dict] = None) -> List[Dict]:
        """Semantic search over documents."""
        try:
            # Query the collection
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_metadata if filter_metadata else None
            )
            
            # Format results
            formatted_results = []
            if results and results['documents'] and len(results['documents']) > 0:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0] if results['metadatas'] else []
                distances = results['distances'][0] if results['distances'] else []
                
                for i, doc in enumerate(documents):
                    result = {
                        "content": doc,
                        "metadata": metadatas[i] if i < len(metadatas) else {},
                        "distance": distances[i] if i < len(distances) else 0.0
                    }
                    formatted_results.append(result)
            
            return formatted_results
        except Exception as e:
            print(f"Error searching: {e}")
            return []
    
    def get_cultural_context(self, text: str, n_results: int = 3) -> List[Dict]:
        """Get cultural context and background for a text passage."""
        return self.search(text, n_results=n_results)
    
    def count_documents(self) -> int:
        """Get total number of documents in vector store"""
        try:
            return self.collection.count()
        except Exception as e:
            print(f"Error counting documents: {e}")
            return 0
    
    def reset_collection(self):
        """Delete and recreate collection (for testing)"""
        try:
            self.client.delete_collection(name=self.collection_name)
            print(f"Deleted collection: {self.collection_name}")
        except Exception as e:
            print(f"Warning: Could not delete collection: {e}")
        
        self._initialize_collection()


# Global vector store instance
_vector_store_instance = None


def get_vector_store() -> VectorStore:
    """
    Get or create global vector store instance (singleton pattern)
    
    Returns:
        VectorStore instance
    """
    global _vector_store_instance
    
    if _vector_store_instance is None:
        _vector_store_instance = VectorStore()
        
        # Initialize with documents if empty
        if _vector_store_instance.count_documents() == 0:
            print("Vector store is empty, loading literature corpus...")
            documents = load_literature_corpus()
            _vector_store_instance.add_documents(documents)
    
    return _vector_store_instance
