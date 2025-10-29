#!/usr/bin/env python3
"""
Bulk ingestion script for arXiv papers
Usage: python ingest_papers.py --source <directory_path>
"""

import sys
import os
import argparse
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

from document_processor.ingestion import BulkIngestionManager
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / 'config' / '.env')

def main():
    parser = argparse.ArgumentParser(description='Bulk ingest arXiv papers')
    parser.add_argument('--source', required=True, help='Directory containing PDF files')
    parser.add_argument('--pattern', default='*.pdf', help='File pattern (default: *.pdf)')
    
    args = parser.parse_args()
    
    print(f"🚀 Starting bulk ingestion from: {args.source}")
    print(f"Pattern: {args.pattern}\n")
    
    manager = BulkIngestionManager()
    results = manager.ingest_directory(args.source, args.pattern)
    
    # Print results
    successful = [r for r in results if r['status'] == 'success']
    failed = [r for r in results if r['status'] == 'failed']
    
    print(f"\n📊 Ingestion Complete!")
    print(f"✓ Successful: {len(successful)}")
    print(f"✗ Failed: {len(failed)}")
    
    if failed:
        print("\n❌ Failed files:")
        for result in failed:
            print(f"  - {result['filename']}: {result.get('error', 'Unknown error')}")
    
    if successful:
        print("\n✅ Successfully ingested:")
        for result in successful:
            print(f"  - {result['filename']} ({result['chunks_created']} chunks)")

if __name__ == '__main__':
    main()
