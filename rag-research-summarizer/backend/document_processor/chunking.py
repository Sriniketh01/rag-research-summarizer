"""
Document Chunking Strategies
Splits documents into overlapping chunks for optimal retrieval
"""

import os
import logging
from typing import List, Dict, Any, Optional
import re

logger = logging.getLogger(__name__)


class DocumentChunker:
    """
    Handles document chunking with configurable strategies
    """
    
    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        strategy: str = 'fixed'
    ):
        self.chunk_size = chunk_size or int(os.getenv('CHUNK_SIZE', 1000))
        self.chunk_overlap = chunk_overlap or int(os.getenv('CHUNK_OVERLAP', 200))
        self.strategy = strategy
        
        logger.info(
            f"DocumentChunker initialized: "
            f"size={self.chunk_size}, overlap={self.chunk_overlap}, "
            f"strategy={self.strategy}"
        )
    
    def chunk_document(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Chunk a document into smaller pieces
        
        Args:
            text: Full document text
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of chunk dictionaries with text, metadata, and positions
        """
        if self.strategy == 'fixed':
            return self._fixed_size_chunking(text, metadata)
        elif self.strategy == 'semantic':
            return self._semantic_chunking(text, metadata)
        elif self.strategy == 'sentence':
            return self._sentence_based_chunking(text, metadata)
        else:
            raise ValueError(f"Unknown chunking strategy: {self.strategy}")
    
    def _fixed_size_chunking(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Fixed-size chunking with overlap
        Most common and reliable approach for RAG
        """
        chunks = []
        text_length = len(text)
        start = 0
        chunk_id = 0
        
        while start < text_length:
            # Calculate end position
            end = min(start + self.chunk_size, text_length)
            
            # Extract chunk
            chunk_text = text[start:end]
            
            # Try to break at sentence boundary if not at end
            if end < text_length:
                # Look for sentence ending punctuation in last 100 chars
                last_period = chunk_text.rfind('.')
                last_question = chunk_text.rfind('?')
                last_exclamation = chunk_text.rfind('!')
                
                sentence_end = max(last_period, last_question, last_exclamation)
                
                # If found a sentence boundary in the last portion, break there
                if sentence_end > len(chunk_text) - 100:
                    end = start + sentence_end + 1
                    chunk_text = text[start:end]
            
            # Create chunk dictionary
            chunk = {
                'chunk_id': chunk_id,
                'text': chunk_text.strip(),
                'start_char': start,
                'end_char': end,
                'metadata': metadata or {}
            }
            
            chunks.append(chunk)
            
            # Move start position with overlap
            start = end - self.chunk_overlap
            chunk_id += 1
            
            # Prevent infinite loop
            if start >= text_length - self.chunk_overlap:
                break
        
        logger.info(f"Created {len(chunks)} chunks using fixed-size strategy")
        return chunks
    
    def _semantic_chunking(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Semantic chunking based on paragraph and section boundaries
        Better for structured documents
        """
        chunks = []
        
        # Split by double newlines (paragraphs)
        paragraphs = re.split(r'\n\n+', text)
        
        current_chunk = ""
        current_start = 0
        chunk_id = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # If adding this paragraph would exceed chunk size, save current chunk
            if len(current_chunk) + len(para) > self.chunk_size and current_chunk:
                chunk = {
                    'chunk_id': chunk_id,
                    'text': current_chunk.strip(),
                    'start_char': current_start,
                    'end_char': current_start + len(current_chunk),
                    'metadata': metadata or {}
                }
                chunks.append(chunk)
                
                # Start new chunk with overlap (last paragraph)
                current_chunk = para + "\n\n"
                current_start = current_start + len(current_chunk) - len(para) - 2
                chunk_id += 1
            else:
                current_chunk += para + "\n\n"
        
        # Add final chunk
        if current_chunk.strip():
            chunk = {
                'chunk_id': chunk_id,
                'text': current_chunk.strip(),
                'start_char': current_start,
                'end_char': current_start + len(current_chunk),
                'metadata': metadata or {}
            }
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} chunks using semantic strategy")
        return chunks
    
    def _sentence_based_chunking(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Sentence-based chunking
        Ensures chunks don't break in middle of sentences
        """
        try:
            import nltk
            try:
                nltk.data.find('tokenizers/punkt')
            except LookupError:
                nltk.download('punkt', quiet=True)
            
            from nltk.tokenize import sent_tokenize
            
            sentences = sent_tokenize(text)
            
        except ImportError:
            logger.warning("NLTK not available, falling back to regex sentence splitting")
            # Simple sentence splitting as fallback
            sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = ""
        current_start = 0
        chunk_id = 0
        
        for sentence in sentences:
            # If adding this sentence would exceed chunk size, save current chunk
            if len(current_chunk) + len(sentence) > self.chunk_size and current_chunk:
                chunk = {
                    'chunk_id': chunk_id,
                    'text': current_chunk.strip(),
                    'start_char': current_start,
                    'end_char': current_start + len(current_chunk),
                    'metadata': metadata or {}
                }
                chunks.append(chunk)
                
                # Start new chunk
                current_chunk = sentence + " "
                current_start = current_start + len(current_chunk) - len(sentence) - 1
                chunk_id += 1
            else:
                current_chunk += sentence + " "
        
        # Add final chunk
        if current_chunk.strip():
            chunk = {
                'chunk_id': chunk_id,
                'text': current_chunk.strip(),
                'start_char': current_start,
                'end_char': current_start + len(current_chunk),
                'metadata': metadata or {}
            }
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} chunks using sentence-based strategy")
        return chunks
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Estimate token count for a text string
        Rough approximation: 1 token ≈ 4 characters
        """
        return len(text) // 4
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might cause issues
        text = text.replace('\x00', '')
        
        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        return text.strip()


class RecursiveChunker:
    """
    Advanced recursive chunking that tries to preserve document structure
    Useful for academic papers with sections, subsections, etc.
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Separators in order of priority
        self.separators = [
            "\n\n\n",  # Major section breaks
            "\n\n",    # Paragraph breaks
            "\n",      # Line breaks
            ". ",      # Sentences
            " ",       # Words
            ""         # Characters
        ]
    
    def chunk_document(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Recursively chunk document trying to preserve structure
        """
        chunks = self._recursive_split(text)
        
        # Format chunks
        formatted_chunks = []
        for i, chunk in enumerate(chunks):
            formatted_chunks.append({
                'chunk_id': i,
                'text': chunk.strip(),
                'start_char': text.find(chunk),
                'end_char': text.find(chunk) + len(chunk),
                'metadata': metadata or {}
            })
        
        return formatted_chunks
    
    def _recursive_split(self, text: str, separator_index: int = 0) -> List[str]:
        """Recursively split text using separators"""
        
        # Base case: text is small enough
        if len(text) <= self.chunk_size:
            return [text]
        
        # Try current separator
        if separator_index >= len(self.separators):
            # If we've exhausted separators, just split by size
            return [text[i:i + self.chunk_size] 
                    for i in range(0, len(text), self.chunk_size - self.chunk_overlap)]
        
        separator = self.separators[separator_index]
        splits = text.split(separator)
        
        # If splitting didn't help, try next separator
        if len(splits) == 1:
            return self._recursive_split(text, separator_index + 1)
        
        # Combine splits into chunks
        chunks = []
        current_chunk = ""
        
        for split in splits:
            if len(current_chunk) + len(split) + len(separator) <= self.chunk_size:
                current_chunk += split + separator
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                
                # If split itself is too large, recursively split it
                if len(split) > self.chunk_size:
                    sub_chunks = self._recursive_split(split, separator_index + 1)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = split + separator
        
        # Add remaining chunk
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
