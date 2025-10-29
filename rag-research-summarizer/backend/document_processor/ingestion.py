"""
Document Ingestion Pipeline
Handles document upload to S3, chunking, embedding, and indexing
"""

import os
import logging
import json
import boto3
from typing import Dict, List, Any, Optional, BinaryIO
from pathlib import Path
import hashlib
from datetime import datetime

from .chunking import DocumentChunker
from .embeddings import EmbeddingGenerator

logger = logging.getLogger(__name__)


class DocumentIngestionPipeline:
    """
    Complete pipeline for ingesting research papers:
    1. Upload to S3
    2. Extract text
    3. Chunk document
    4. Generate embeddings
    5. Index in vector store
    """
    
    def __init__(self):
        # Initialize AWS S3 client
        self.s3_client = boto3.client(
            's3',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
        
        if not self.bucket_name:
            raise ValueError("S3_BUCKET_NAME not set in environment")
        
        # Initialize components
        self.chunker = DocumentChunker()
        self.embedding_generator = EmbeddingGenerator()
        
        # Initialize vector store client
        vector_db_type = os.getenv('VECTOR_DB_TYPE', 'opensearch')
        if vector_db_type == 'opensearch':
            from ..vector_store.opensearch_client import OpenSearchClient
            self.vector_store = OpenSearchClient()
        elif vector_db_type == 'pinecone':
            from ..vector_store.pinecone_client import PineconeClient
            self.vector_store = PineconeClient()
        else:
            raise ValueError(f"Unsupported vector DB type: {vector_db_type}")
        
        logger.info("DocumentIngestionPipeline initialized")
    
    def process_document(
        self,
        file: BinaryIO,
        metadata: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a single document through the complete pipeline
        
        Args:
            file: File object (from Flask request.files)
            metadata: Optional JSON string with document metadata
            
        Returns:
            Dictionary with processing results
        """
        try:
            filename = file.filename
            logger.info(f"Processing document: {filename}")
            
            # Generate document ID
            document_id = self._generate_document_id(filename)
            
            # Parse metadata
            doc_metadata = json.loads(metadata) if metadata else {}
            doc_metadata['filename'] = filename
            doc_metadata['document_id'] = document_id
            doc_metadata['upload_timestamp'] = datetime.now().isoformat()
            
            # Step 1: Upload to S3
            s3_key = f"documents/{document_id}/{filename}"
            s3_location = self._upload_to_s3(file, s3_key)
            logger.info(f"Uploaded to S3: {s3_location}")
            
            # Step 2: Extract text
            file.seek(0)  # Reset file pointer
            text_content = self._extract_text(file, filename)
            logger.info(f"Extracted {len(text_content)} characters")
            
            # Step 3: Chunk the document
            chunks = self.chunker.chunk_document(
                text_content,
                metadata=doc_metadata
            )
            logger.info(f"Created {len(chunks)} chunks")
            
            # Step 4: Generate embeddings
            embeddings = self.embedding_generator.generate_embeddings(
                [chunk['text'] for chunk in chunks]
            )
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # Step 5: Prepare data for indexing
            indexed_chunks = []
            for chunk, embedding in zip(chunks, embeddings):
                indexed_chunks.append({
                    'id': f"{document_id}_{chunk['chunk_id']}",
                    'document_id': document_id,
                    'text': chunk['text'],
                    'embedding': embedding,
                    'metadata': {
                        **doc_metadata,
                        'chunk_id': chunk['chunk_id'],
                        'start_char': chunk['start_char'],
                        'end_char': chunk['end_char'],
                        's3_location': s3_location
                    }
                })
            
            # Step 6: Index in vector store
            self.vector_store.index_documents(indexed_chunks)
            logger.info(f"Indexed {len(indexed_chunks)} chunks in vector store")
            
            return {
                'document_id': document_id,
                'filename': filename,
                's3_location': s3_location,
                'chunks_created': len(chunks),
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            raise
    
    def _generate_document_id(self, filename: str) -> str:
        """Generate unique document ID"""
        timestamp = datetime.now().isoformat()
        unique_string = f"{filename}_{timestamp}"
        return hashlib.md5(unique_string.encode()).hexdigest()
    
    def _upload_to_s3(self, file: BinaryIO, s3_key: str) -> str:
        """Upload file to S3"""
        try:
            self.s3_client.upload_fileobj(
                file,
                self.bucket_name,
                s3_key,
                ExtraArgs={
                    'ServerSideEncryption': 'AES256',
                    'ContentType': self._get_content_type(s3_key)
                }
            )
            
            return f"s3://{self.bucket_name}/{s3_key}"
            
        except Exception as e:
            logger.error(f"S3 upload error: {str(e)}")
            raise
    
    def _get_content_type(self, filename: str) -> str:
        """Get content type based on file extension"""
        extension = Path(filename).suffix.lower()
        content_types = {
            '.pdf': 'application/pdf',
            '.txt': 'text/plain',
            '.md': 'text/markdown'
        }
        return content_types.get(extension, 'application/octet-stream')
    
    def _extract_text(self, file: BinaryIO, filename: str) -> str:
        """Extract text from various file formats"""
        extension = Path(filename).suffix.lower()
        
        if extension == '.pdf':
            return self._extract_pdf_text(file)
        elif extension == '.txt':
            return file.read().decode('utf-8')
        elif extension == '.md':
            return file.read().decode('utf-8')
        else:
            raise ValueError(f"Unsupported file type: {extension}")
    
    def _extract_pdf_text(self, file: BinaryIO) -> str:
        """Extract text from PDF file"""
        try:
            import pdfplumber
            
            text_parts = []
            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
            
            return "\n\n".join(text_parts)
            
        except ImportError:
            logger.warning("pdfplumber not available, falling back to PyPDF2")
            return self._extract_pdf_text_fallback(file)
    
    def _extract_pdf_text_fallback(self, file: BinaryIO) -> str:
        """Fallback PDF text extraction using PyPDF2"""
        try:
            from PyPDF2 import PdfReader
            
            file.seek(0)
            reader = PdfReader(file)
            
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            return "\n\n".join(text_parts)
            
        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            raise
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in S3"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix='documents/'
            )
            
            documents = []
            for obj in response.get('Contents', []):
                documents.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat()
                })
            
            return documents
            
        except Exception as e:
            logger.error(f"Error listing documents: {str(e)}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """Delete document from S3 and vector store"""
        try:
            # Delete from S3
            prefix = f"documents/{document_id}/"
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            for obj in response.get('Contents', []):
                self.s3_client.delete_object(
                    Bucket=self.bucket_name,
                    Key=obj['Key']
                )
            
            # Delete from vector store
            self.vector_store.delete_document(document_id)
            
            logger.info(f"Deleted document: {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            raise
    
    def get_document_count(self) -> int:
        """Get total number of documents"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix='documents/',
                Delimiter='/'
            )
            
            # Count unique document folders
            return len(response.get('CommonPrefixes', []))
            
        except Exception as e:
            logger.error(f"Error getting document count: {str(e)}")
            return 0


class BulkIngestionManager:
    """Manager for bulk ingestion of multiple documents"""
    
    def __init__(self):
        self.pipeline = DocumentIngestionPipeline()
    
    def ingest_directory(
        self,
        directory_path: str,
        file_pattern: str = "*.pdf"
    ) -> List[Dict[str, Any]]:
        """
        Ingest all files matching pattern from a directory
        
        Args:
            directory_path: Path to directory containing documents
            file_pattern: Glob pattern for matching files
            
        Returns:
            List of ingestion results
        """
        from glob import glob
        
        directory = Path(directory_path)
        files = list(directory.glob(file_pattern))
        
        logger.info(f"Found {len(files)} files to ingest")
        
        results = []
        for file_path in files:
            try:
                with open(file_path, 'rb') as f:
                    # Create a simple file object wrapper
                    f.filename = file_path.name
                    result = self.pipeline.process_document(f)
                    results.append(result)
                    logger.info(f"Successfully ingested: {file_path.name}")
            except Exception as e:
                logger.error(f"Failed to ingest {file_path.name}: {str(e)}")
                results.append({
                    'filename': file_path.name,
                    'status': 'failed',
                    'error': str(e)
                })
        
        return results
