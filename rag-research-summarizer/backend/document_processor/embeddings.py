"""
Embedding Generation Module
Generates vector embeddings using OpenAI or AWS Bedrock
"""

import os
import logging
from typing import List
import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate embeddings for text chunks"""
    
    def __init__(self):
        self.provider = os.getenv('EMBEDDING_PROVIDER', 'openai')
        
        if self.provider == 'openai':
            self._init_openai()
        elif self.provider == 'bedrock':
            self._init_bedrock()
        else:
            raise ValueError(f"Unsupported embedding provider: {self.provider}")
        
        logger.info(f"EmbeddingGenerator initialized with: {self.provider}")
    
    def _init_openai(self):
        """Initialize OpenAI client"""
        from openai import OpenAI
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')
        self.dimension = int(os.getenv('EMBEDDING_DIMENSION', 1536))
    
    def _init_bedrock(self):
        """Initialize Bedrock client"""
        import boto3
        self.client = boto3.client('bedrock-runtime', 
                                   region_name=os.getenv('AWS_REGION', 'us-east-1'))
        self.model = os.getenv('BEDROCK_EMBEDDING_MODEL', 'amazon.titan-embed-text-v1')
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for list of texts"""
        if self.provider == 'openai':
            return self._generate_openai_embeddings(texts)
        elif self.provider == 'bedrock':
            return self._generate_bedrock_embeddings(texts)
    
    def _generate_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenAI"""
        response = self.client.embeddings.create(
            input=texts,
            model=self.model
        )
        return [item.embedding for item in response.data]
    
    def _generate_bedrock_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Bedrock"""
        import json
        embeddings = []
        for text in texts:
            body = json.dumps({"inputText": text})
            response = self.client.invoke_model(
                modelId=self.model,
                body=body
            )
            response_body = json.loads(response['body'].read())
            embeddings.append(response_body['embedding'])
        return embeddings

