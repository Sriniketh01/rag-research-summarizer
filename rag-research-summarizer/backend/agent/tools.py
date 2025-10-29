"""
Tools for Bedrock Agent: Web Search and Vector Store Retrieval
"""

import os
import logging
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseTool(ABC):
    """Base class for agent tools"""
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Execute the tool"""
        pass


class WebSearchTool(BaseTool):
    """
    Web search tool using SerpAPI or Tavily
    Provides real-time information from the web
    """
    
    def __init__(self):
        self.provider = os.getenv('WEB_SEARCH_PROVIDER', 'serpapi')
        
        if self.provider == 'serpapi':
            self._init_serpapi()
        elif self.provider == 'tavily':
            self._init_tavily()
        else:
            raise ValueError(f"Unsupported web search provider: {self.provider}")
        
        logger.info(f"WebSearchTool initialized with provider: {self.provider}")
    
    def _init_serpapi(self):
        """Initialize SerpAPI client"""
        try:
            from serpapi import GoogleSearch
            self.api_key = os.getenv('SERPAPI_API_KEY')
            if not self.api_key:
                raise ValueError("SERPAPI_API_KEY not found in environment")
            self.search_engine = GoogleSearch
        except ImportError:
            logger.error("google-search-results package not installed")
            raise
    
    def _init_tavily(self):
        """Initialize Tavily client"""
        try:
            from tavily import TavilyClient
            self.api_key = os.getenv('TAVILY_API_KEY')
            if not self.api_key:
                raise ValueError("TAVILY_API_KEY not found in environment")
            self.client = TavilyClient(api_key=self.api_key)
        except ImportError:
            logger.error("tavily-python package not installed")
            raise
    
    def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        """
        Execute web search
        
        Args:
            query: Search query string
            num_results: Number of results to return
            
        Returns:
            List of search results with title, URL, snippet, date
        """
        try:
            if self.provider == 'serpapi':
                return self._search_serpapi(query, num_results)
            elif self.provider == 'tavily':
                return self._search_tavily(query, num_results)
        except Exception as e:
            logger.error(f"Web search error: {str(e)}")
            return []
    
    def _search_serpapi(self, query: str, num_results: int) -> List[Dict[str, Any]]:
        """Search using SerpAPI"""
        
        params = {
            "q": query,
            "api_key": self.api_key,
            "num": num_results,
            "engine": "google"
        }
        
        search = self.search_engine(params)
        results = search.get_dict()
        
        formatted_results = []
        
        # Extract organic results
        for result in results.get('organic_results', [])[:num_results]:
            formatted_results.append({
                'title': result.get('title', ''),
                'url': result.get('link', ''),
                'snippet': result.get('snippet', ''),
                'date': result.get('date', 'Recent')
            })
        
        return formatted_results
    
    def _search_tavily(self, query: str, num_results: int) -> List[Dict[str, Any]]:
        """Search using Tavily"""
        
        response = self.client.search(
            query=query,
            max_results=num_results,
            search_depth="advanced"
        )
        
        formatted_results = []
        
        for result in response.get('results', []):
            formatted_results.append({
                'title': result.get('title', ''),
                'url': result.get('url', ''),
                'snippet': result.get('content', ''),
                'date': result.get('published_date', 'Recent')
            })
        
        return formatted_results
    
    def execute(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """Execute method for BaseTool interface"""
        return self.search(query, kwargs.get('num_results', 5))


class VectorStoreTool(BaseTool):
    """
    Vector store retrieval tool
    Retrieves relevant document chunks from the indexed arXiv papers
    """
    
    def __init__(self):
        self.vector_db_type = os.getenv('VECTOR_DB_TYPE', 'opensearch')
        
        if self.vector_db_type == 'opensearch':
            from ..vector_store.opensearch_client import OpenSearchClient
            self.client = OpenSearchClient()
        elif self.vector_db_type == 'pinecone':
            from ..vector_store.pinecone_client import PineconeClient
            self.client = PineconeClient()
        else:
            raise ValueError(f"Unsupported vector DB type: {self.vector_db_type}")
        
        logger.info(f"VectorStoreTool initialized with: {self.vector_db_type}")
    
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        similarity_threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents from vector store
        
        Args:
            query: Query string
            top_k: Number of top results to return
            similarity_threshold: Minimum similarity score
            
        Returns:
            List of document chunks with metadata and scores
        """
        try:
            if similarity_threshold is None:
                similarity_threshold = float(os.getenv('SIMILARITY_THRESHOLD', 0.7))
            
            results = self.client.search(
                query=query,
                top_k=top_k,
                min_score=similarity_threshold
            )
            
            logger.info(f"Retrieved {len(results)} chunks from vector store")
            return results
            
        except Exception as e:
            logger.error(f"Vector store retrieval error: {str(e)}")
            return []
    
    def execute(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """Execute method for BaseTool interface"""
        return self.retrieve(
            query,
            kwargs.get('top_k', 5),
            kwargs.get('similarity_threshold')
        )


class ToolRegistry:
    """
    Registry for managing and accessing agent tools
    """
    
    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register default tools"""
        try:
            self.register('web_search', WebSearchTool())
            self.register('vector_store', VectorStoreTool())
            logger.info("Default tools registered successfully")
        except Exception as e:
            logger.error(f"Error registering default tools: {str(e)}")
            raise
    
    def register(self, name: str, tool: BaseTool):
        """Register a new tool"""
        self.tools[name] = tool
        logger.info(f"Tool registered: {name}")
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name"""
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """List all registered tools"""
        return list(self.tools.keys())
    
    def execute_tool(self, name: str, *args, **kwargs) -> Any:
        """Execute a tool by name"""
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        return tool.execute(*args, **kwargs)


# Tool specifications for Bedrock Agent API
TOOL_SPECIFICATIONS = {
    "web_search": {
        "name": "web_search",
        "description": "Search the web for recent, real-time information. Use this when the query requires current events, news, or information not in academic papers.",
        "parameters": {
            "query": {
                "type": "string",
                "description": "The search query",
                "required": True
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return (default: 5)",
                "required": False
            }
        }
    },
    "vector_store": {
        "name": "vector_store_search",
        "description": "Search the academic knowledge base (arXiv papers) for relevant research information. Use this for domain-specific, technical, or academic queries.",
        "parameters": {
            "query": {
                "type": "string",
                "description": "The search query",
                "required": True
            },
            "top_k": {
                "type": "integer",
                "description": "Number of document chunks to retrieve (default: 5)",
                "required": False
            }
        }
    }
}
