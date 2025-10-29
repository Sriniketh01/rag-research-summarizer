#!/usr/bin/env python3
"""
Test script for querying the RAG system
"""

import sys
import os
from pathlib import Path
import argparse
import json

sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

from agent.bedrock_agent import BedrockRAGAgent
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / 'config' / '.env')

# Test queries
DEFAULT_QUERIES = [
    "Tell me about Mistral AI",
    "What are the latest developments in large language models?",
    "Explain retrieval augmented generation",
    "What is the transformer architecture?"
]

def test_query(agent, query, use_web=True, use_vector=True):
    """Test a single query"""
    print(f"\n{'='*80}")
    print(f"Query: {query}")
    print(f"Sources: {'Vector Store' if use_vector else ''} {'+' if use_vector and use_web else ''} {'Web Search' if use_web else ''}")
    print(f"{'='*80}\n")
    
    try:
        result = agent.process_query(
            query=query,
            use_web_search=use_web,
            use_vector_store=use_vector
        )
        
        print("SUMMARY:")
        print(result['summary'])
        print("\nSOURCES:")
        print(f"  Academic: {len(result['sources']['academic'])}")
        print(f"  Web: {len(result['sources']['web'])}")
        print("\nCITATIONS:")
        for cite in result['citations']:
            print(f"  - {cite['id']} ({cite['type']}) - used {cite['count']}x")
        
        return True
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Test RAG queries')
    parser.add_argument('--query', help='Single query to test')
    parser.add_argument('--no-web', action='store_true', help='Disable web search')
    parser.add_argument('--no-vector', action='store_true', help='Disable vector store')
    
    args = parser.parse_args()
    
    print("🚀 Initializing RAG Agent...")
    agent = BedrockRAGAgent()
    print("✓ Agent ready\n")
    
    queries = [args.query] if args.query else DEFAULT_QUERIES
    
    results = []
    for query in queries:
        success = test_query(
            agent, 
            query,
            use_web=not args.no_web,
            use_vector=not args.no_vector
        )
        results.append(success)
    
    print(f"\n{'='*80}")
    print(f"RESULTS: {sum(results)}/{len(results)} queries successful")
    print(f"{'='*80}")

if __name__ == '__main__':
    main()
