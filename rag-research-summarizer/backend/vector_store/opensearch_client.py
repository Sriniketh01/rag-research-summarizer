"""OpenSearch Vector Store Client"""
import os, logging
from typing import List, Dict, Any
from opensearchpy import OpenSearch, RequestsHttpConnection

logger = logging.getLogger(__name__)

class OpenSearchClient:
    def __init__(self):
        self.endpoint = os.getenv('OPENSEARCH_ENDPOINT', '').replace('https://', '')
        self.index_name = os.getenv('OPENSEARCH_INDEX_NAME', 'arxiv-papers')
        self.client = OpenSearch(
            hosts=[{'host': self.endpoint, 'port': 443}],
            http_auth=(os.getenv('OPENSEARCH_USERNAME', 'admin'), os.getenv('OPENSEARCH_PASSWORD')),
            use_ssl=True, verify_certs=True, connection_class=RequestsHttpConnection
        )
        self._create_index_if_not_exists()
    
    def _create_index_if_not_exists(self):
        if not self.client.indices.exists(index=self.index_name):
            self.client.indices.create(index=self.index_name, body={
                "settings": {"index": {"knn": True}},
                "mappings": {"properties": {
                    "embedding": {"type": "knn_vector", "dimension": 1536},
                    "text": {"type": "text"}, "document_id": {"type": "keyword"},
                    "metadata": {"type": "object"}
                }}
            })
    
    def index_documents(self, documents: List[Dict]):
        for doc in documents:
            self.client.index(index=self.index_name, id=doc['id'], body={
                'embedding': doc['embedding'], 'text': doc['text'],
                'document_id': doc['document_id'], 'metadata': doc['metadata']
            })
        self.client.indices.refresh(index=self.index_name)
    
    def search(self, query: str, top_k: int = 5, min_score: float = 0.7) -> List[Dict]:
        from ..document_processor.embeddings import EmbeddingGenerator
        query_emb = EmbeddingGenerator().generate_embeddings([query])[0]
        response = self.client.search(index=self.index_name, body={
            "size": top_k, "query": {"knn": {"embedding": {"vector": query_emb, "k": top_k}}}
        })
        return [{'text': h['_source']['text'], 'score': h['_score'], 
                 'metadata': h['_source']['metadata'], 'document_id': h['_source']['document_id']} 
                for h in response['hits']['hits'] if h['_score'] >= min_score]
    
    def delete_document(self, document_id: str):
        self.client.delete_by_query(index=self.index_name, 
                                    body={"query": {"term": {"document_id": document_id}}})
