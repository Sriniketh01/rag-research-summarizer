"""Pinecone Vector Store Client"""
import os, logging
from typing import List, Dict, Any
import pinecone

logger = logging.getLogger(__name__)

class PineconeClient:
    def __init__(self):
        pinecone.init(api_key=os.getenv('PINECONE_API_KEY'), 
                     environment=os.getenv('PINECONE_ENVIRONMENT'))
        self.index_name = os.getenv('PINECONE_INDEX_NAME', 'arxiv-papers')
        if self.index_name not in pinecone.list_indexes():
            pinecone.create_index(self.index_name, dimension=1536, metric='cosine')
        self.index = pinecone.Index(self.index_name)
    
    def index_documents(self, documents: List[Dict]):
        vectors = [(d['id'], d['embedding'], {
            'text': d['text'], 'document_id': d['document_id'], **d['metadata']
        }) for d in documents]
        self.index.upsert(vectors=vectors)
    
    def search(self, query: str, top_k: int = 5, min_score: float = 0.7) -> List[Dict]:
        from ..document_processor.embeddings import EmbeddingGenerator
        query_emb = EmbeddingGenerator().generate_embeddings([query])[0]
        results = self.index.query(vector=query_emb, top_k=top_k, include_metadata=True)
        return [{'text': m['metadata']['text'], 'score': m['score'], 
                 'metadata': m['metadata'], 'document_id': m['metadata']['document_id']} 
                for m in results['matches'] if m['score'] >= min_score]
    
    def delete_document(self, document_id: str):
        self.index.delete(filter={"document_id": document_id})
