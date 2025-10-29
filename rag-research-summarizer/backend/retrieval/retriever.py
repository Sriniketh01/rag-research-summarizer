"""Hybrid Retriever combining vector and keyword search"""
import os, logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class HybridRetriever:
    """Manages retrieval from vector store with optional reranking"""
    
    def __init__(self):
        vector_db_type = os.getenv('VECTOR_DB_TYPE', 'opensearch')
        if vector_db_type == 'opensearch':
            from ..vector_store.opensearch_client import OpenSearchClient
            self.client = OpenSearchClient()
        else:
            from ..vector_store.pinecone_client import PineconeClient
            self.client = PineconeClient()
        logger.info(f"HybridRetriever initialized with {vector_db_type}")
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search vector store for relevant chunks"""
        return self.client.search(query, top_k)
    
    def get_chunk_count(self) -> int:
        """Get total number of chunks in vector store"""
        return 0  # Placeholder - implement based on vector store
