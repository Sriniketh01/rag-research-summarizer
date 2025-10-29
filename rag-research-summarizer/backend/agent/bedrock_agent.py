"""
AWS Bedrock Agent Implementation for RAG
Orchestrates retrieval from vector store and web search, then synthesizes results
"""

import boto3
import json
import logging
from typing import Dict, List, Any, Optional
import os
from datetime import datetime

from .tools import WebSearchTool, VectorStoreTool

logger = logging.getLogger(__name__)


class BedrockRAGAgent:
    """
    Bedrock Agent that orchestrates dual-source RAG:
    1. Vector store retrieval (arXiv papers)
    2. Web search (real-time information)
    3. Synthesis and citation generation
    """
    
    def __init__(self):
        self.bedrock_client = boto3.client(
            'bedrock-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        
        self.bedrock_agent_client = boto3.client(
            'bedrock-agent-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        
        self.model_id = os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')
        self.agent_id = os.getenv('BEDROCK_AGENT_ID')
        self.agent_alias_id = os.getenv('BEDROCK_AGENT_ALIAS_ID')
        
        # Initialize tools
        self.web_search_tool = WebSearchTool()
        self.vector_store_tool = VectorStoreTool()
        
        logger.info(f"BedrockRAGAgent initialized with model: {self.model_id}")
    
    def process_query(
        self,
        query: str,
        use_web_search: bool = True,
        use_vector_store: bool = True,
        max_tokens: int = 4000
    ) -> Dict[str, Any]:
        """
        Process a query through the RAG pipeline
        
        Args:
            query: User query string
            use_web_search: Whether to use web search
            use_vector_store: Whether to use vector store
            max_tokens: Maximum tokens for response
            
        Returns:
            Dictionary containing summary, citations, and sources
        """
        try:
            logger.info(f"Processing query: {query}")
            
            # Step 1: Retrieve from both sources
            vector_results = []
            web_results = []
            
            if use_vector_store:
                logger.info("Retrieving from vector store...")
                vector_results = self.vector_store_tool.retrieve(query)
                logger.info(f"Retrieved {len(vector_results)} chunks from vector store")
            
            if use_web_search:
                logger.info("Performing web search...")
                web_results = self.web_search_tool.search(query)
                logger.info(f"Retrieved {len(web_results)} web results")
            
            # Step 2: Prepare context for the agent
            context = self._prepare_context(vector_results, web_results)
            
            # Step 3: Generate synthesis using Bedrock
            if self.agent_id and self.agent_alias_id:
                # Use Bedrock Agent if configured
                response = self._invoke_bedrock_agent(query, context)
            else:
                # Fallback to direct model invocation
                response = self._invoke_bedrock_model(query, context, max_tokens)
            
            # Step 4: Extract citations and format response
            result = self._format_response(response, vector_results, web_results)
            
            logger.info("Query processed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            raise
    
    def _prepare_context(
        self,
        vector_results: List[Dict],
        web_results: List[Dict]
    ) -> str:
        """Prepare combined context from both retrieval sources"""
        
        context_parts = []
        
        # Add vector store results (academic papers)
        if vector_results:
            context_parts.append("=== ACADEMIC KNOWLEDGE BASE (arXiv Papers) ===\n")
            for idx, result in enumerate(vector_results, 1):
                context_parts.append(
                    f"[Document {idx}] {result['metadata'].get('title', 'Unknown')}\n"
                    f"Source: {result['metadata'].get('source', 'arXiv')}\n"
                    f"Content: {result['text']}\n"
                    f"---\n"
                )
        
        # Add web search results
        if web_results:
            context_parts.append("\n=== RECENT WEB INFORMATION ===\n")
            for idx, result in enumerate(web_results, 1):
                context_parts.append(
                    f"[Web Source {idx}] {result.get('title', 'Unknown')}\n"
                    f"URL: {result.get('url', 'N/A')}\n"
                    f"Date: {result.get('date', 'Recent')}\n"
                    f"Content: {result.get('snippet', '')}\n"
                    f"---\n"
                )
        
        return "\n".join(context_parts)
    
    def _invoke_bedrock_agent(
        self,
        query: str,
        context: str
    ) -> Dict[str, Any]:
        """Invoke Bedrock Agent for orchestrated RAG"""
        
        try:
            response = self.bedrock_agent_client.invoke_agent(
                agentId=self.agent_id,
                agentAliasId=self.agent_alias_id,
                sessionId=f"session-{datetime.now().timestamp()}",
                inputText=f"Context:\n{context}\n\nUser Query: {query}"
            )
            
            # Parse streaming response
            completion = ""
            for event in response['completion']:
                if 'chunk' in event:
                    chunk = event['chunk']
                    if 'bytes' in chunk:
                        completion += chunk['bytes'].decode('utf-8')
            
            return {'completion': completion}
            
        except Exception as e:
            logger.error(f"Error invoking Bedrock Agent: {str(e)}")
            # Fallback to direct model invocation
            return self._invoke_bedrock_model(query, context, 4000)
    
    def _invoke_bedrock_model(
        self,
        query: str,
        context: str,
        max_tokens: int
    ) -> Dict[str, Any]:
        """Direct invocation of Bedrock foundation model"""
        
        # Construct synthesis prompt
        prompt = self._build_synthesis_prompt(query, context)
        
        # Prepare request body based on model type
        if "claude" in self.model_id.lower():
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.7,
                "top_p": 0.9
            }
        else:
            # Generic format for other models
            body = {
                "inputText": prompt,
                "textGenerationConfig": {
                    "maxTokenCount": max_tokens,
                    "temperature": 0.7,
                    "topP": 0.9
                }
            }
        
        try:
            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(body)
            )
            
            response_body = json.loads(response['body'].read())
            
            # Extract completion based on model type
            if "claude" in self.model_id.lower():
                completion = response_body['content'][0]['text']
            else:
                completion = response_body.get('results', [{}])[0].get('outputText', '')
            
            return {'completion': completion}
            
        except Exception as e:
            logger.error(f"Error invoking Bedrock model: {str(e)}")
            raise
    
    def _build_synthesis_prompt(self, query: str, context: str) -> str:
        """Build prompt for synthesis and citation"""
        
        return f"""You are a research assistant that synthesizes information from academic papers and web sources.

Context Information:
{context}

User Query: {query}

Instructions:
1. Synthesize information from BOTH academic sources (arXiv papers) and web sources
2. Provide a comprehensive, well-structured summary
3. Include specific citations in the format [Document X] for academic sources and [Web Source Y] for web results
4. Ensure factual accuracy and avoid hallucinations
5. If information is conflicting, acknowledge the discrepancy
6. Highlight recent developments from web sources vs established knowledge from papers
7. Keep the response concise but complete (aim for 300-500 words)

Provide your synthesized summary with inline citations:"""
    
    def _format_response(
        self,
        response: Dict[str, Any],
        vector_results: List[Dict],
        web_results: List[Dict]
    ) -> Dict[str, Any]:
        """Format the final response with citations and sources"""
        
        completion = response.get('completion', '')
        
        # Extract citations from the completion
        citations = self._extract_citations(completion)
        
        # Build sources list
        sources = {
            'academic': [],
            'web': []
        }
        
        for idx, result in enumerate(vector_results, 1):
            sources['academic'].append({
                'id': f"Document {idx}",
                'title': result['metadata'].get('title', 'Unknown'),
                'authors': result['metadata'].get('authors', []),
                'source': result['metadata'].get('source', 'arXiv'),
                'url': result['metadata'].get('url', ''),
                'relevance_score': result.get('score', 0)
            })
        
        for idx, result in enumerate(web_results, 1):
            sources['web'].append({
                'id': f"Web Source {idx}",
                'title': result.get('title', 'Unknown'),
                'url': result.get('url', ''),
                'date': result.get('date', 'Recent'),
                'snippet': result.get('snippet', '')
            })
        
        return {
            'summary': completion,
            'citations': citations,
            'sources': sources,
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'model_id': self.model_id,
                'vector_results_count': len(vector_results),
                'web_results_count': len(web_results)
            }
        }
    
    def _extract_citations(self, text: str) -> List[Dict[str, str]]:
        """Extract citation markers from the generated text"""
        
        import re
        
        citations = []
        
        # Find all [Document X] citations
        doc_citations = re.findall(r'\[Document (\d+)\]', text)
        for doc_num in set(doc_citations):
            citations.append({
                'type': 'academic',
                'id': f"Document {doc_num}",
                'count': doc_citations.count(doc_num)
            })
        
        # Find all [Web Source X] citations
        web_citations = re.findall(r'\[Web Source (\d+)\]', text)
        for web_num in set(web_citations):
            citations.append({
                'type': 'web',
                'id': f"Web Source {web_num}",
                'count': web_citations.count(web_num)
            })
        
        return citations


class AgentConfigurationManager:
    """Helper class to set up and configure Bedrock Agents via API"""
    
    def __init__(self):
        self.bedrock_agent_client = boto3.client(
            'bedrock-agent',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
    
    def create_agent(self, agent_name: str, description: str) -> str:
        """Create a new Bedrock Agent"""
        
        instruction = """You are a research synthesis agent that combines information from academic papers and web searches.
        
Your task is to:
1. Analyze the provided context from both academic sources and web results
2. Synthesize a comprehensive summary that integrates both types of information
3. Properly cite all sources using [Document X] for academic sources and [Web Source Y] for web sources
4. Highlight recent developments and compare them with established academic knowledge
5. Maintain factual accuracy and avoid speculation

Always provide inline citations for every claim you make."""
        
        try:
            response = self.bedrock_agent_client.create_agent(
                agentName=agent_name,
                description=description,
                instruction=instruction,
                foundationModel=os.getenv('BEDROCK_MODEL_ID'),
                agentResourceRoleArn=os.getenv('BEDROCK_AGENT_ROLE_ARN')
            )
            
            agent_id = response['agent']['agentId']
            logger.info(f"Created agent: {agent_id}")
            return agent_id
            
        except Exception as e:
            logger.error(f"Error creating agent: {str(e)}")
            raise
