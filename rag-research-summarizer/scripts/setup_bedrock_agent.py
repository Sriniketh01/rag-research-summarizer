#!/usr/bin/env python3
"""
Script to automatically configure AWS Bedrock Agent
Run this after setting up your AWS credentials
"""

import boto3
import json
import os
import sys
from dotenv import load_dotenv

load_dotenv('../config/.env')

def setup_bedrock_agent():
    """Create and configure Bedrock Agent for RAG"""
    
    client = boto3.client('bedrock-agent', region_name=os.getenv('AWS_REGION', 'us-east-1'))
    
    agent_name = "rag-research-summarizer-agent"
    
    try:
        # Create agent
        print("Creating Bedrock Agent...")
        response = client.create_agent(
            agentName=agent_name,
            description="Dual-source RAG agent for research synthesis",
            instruction="""You are a research synthesis agent. Your task is to:
            1. Analyze context from both academic papers and web sources
            2. Synthesize comprehensive summaries
            3. Properly cite all sources using [Document X] and [Web Source Y] format
            4. Highlight recent developments vs established knowledge
            5. Maintain factual accuracy""",
            foundationModel=os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0'),
            idleSessionTTLInSeconds=600
        )
        
        agent_id = response['agent']['agentId']
        print(f"✓ Agent created: {agent_id}")
        
        # Prepare agent
        print("Preparing agent...")
        client.prepare_agent(agentId=agent_id)
        print("✓ Agent prepared")
        
        # Create alias
        print("Creating agent alias...")
        alias_response = client.create_agent_alias(
            agentId=agent_id,
            agentAliasName="production"
        )
        
        agent_alias_id = alias_response['agentAlias']['agentAliasId']
        print(f"✓ Agent alias created: {agent_alias_id}")
        
        # Update .env file
        print("\nUpdating .env file...")
        env_path = '../config/.env'
        with open(env_path, 'r') as f:
            env_content = f.read()
        
        env_content = env_content.replace('your_agent_id_here', agent_id)
        env_content = env_content.replace('your_agent_alias_here', agent_alias_id)
        
        with open(env_path, 'w') as f:
            f.write(env_content)
        
        print("✓ .env file updated")
        print("\n✅ Bedrock Agent setup complete!")
        print(f"\nAgent ID: {agent_id}")
        print(f"Agent Alias ID: {agent_alias_id}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    setup_bedrock_agent()
