"""
Main Flask Application for RAG Research Summarizer
Handles API endpoints for document upload, query processing, and agent interaction
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
import logging
from pathlib import Path

# Import custom modules
from agent.bedrock_agent import BedrockRAGAgent
from document_processor.ingestion import DocumentIngestionPipeline
from retrieval.retriever import HybridRetriever

# Load environment variables
load_dotenv(Path(__file__).parent.parent / 'config' / '.env')

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.getenv('LOG_FILE', 'app.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app, origins=os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(','))

# Initialize components
try:
    rag_agent = BedrockRAGAgent()
    ingestion_pipeline = DocumentIngestionPipeline()
    retriever = HybridRetriever()
    logger.info("Application components initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize components: {str(e)}")
    raise


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'RAG Research Summarizer',
        'version': '1.0.0'
    }), 200


@app.route('/api/query', methods=['POST'])
def process_query():
    """
    Process user query through the RAG agent
    
    Request body:
    {
        "query": "Tell me about Mistral",
        "use_web_search": true,
        "use_vector_store": true
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({'error': 'Query is required'}), 400
        
        query = data['query']
        use_web_search = data.get('use_web_search', True)
        use_vector_store = data.get('use_vector_store', True)
        
        logger.info(f"Processing query: {query}")
        
        # Process query through Bedrock Agent
        result = rag_agent.process_query(
            query=query,
            use_web_search=use_web_search,
            use_vector_store=use_vector_store
        )
        
        return jsonify({
            'success': True,
            'query': query,
            'summary': result['summary'],
            'citations': result['citations'],
            'sources': result['sources'],
            'metadata': result.get('metadata', {})
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/upload', methods=['POST'])
def upload_document():
    """
    Upload research paper to S3 and process for RAG
    
    Form data:
    - file: PDF/TXT file
    - metadata: JSON string with document metadata
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Get optional metadata
        metadata = request.form.get('metadata', '{}')
        
        logger.info(f"Processing uploaded file: {file.filename}")
        
        # Process and ingest document
        result = ingestion_pipeline.process_document(
            file=file,
            metadata=metadata
        )
        
        return jsonify({
            'success': True,
            'message': 'Document uploaded and processed successfully',
            'document_id': result['document_id'],
            'chunks_created': result['chunks_created'],
            's3_location': result['s3_location']
        }), 200
        
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/documents', methods=['GET'])
def list_documents():
    """List all documents in the vector store"""
    try:
        documents = ingestion_pipeline.list_documents()
        
        return jsonify({
            'success': True,
            'documents': documents,
            'count': len(documents)
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/documents/<document_id>', methods=['DELETE'])
def delete_document(document_id):
    """Delete a document from S3 and vector store"""
    try:
        result = ingestion_pipeline.delete_document(document_id)
        
        return jsonify({
            'success': True,
            'message': f'Document {document_id} deleted successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/search', methods=['POST'])
def search_documents():
    """
    Search for relevant documents without full RAG synthesis
    
    Request body:
    {
        "query": "Mistral",
        "top_k": 5
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({'error': 'Query is required'}), 400
        
        query = data['query']
        top_k = data.get('top_k', 5)
        
        logger.info(f"Searching for: {query}")
        
        # Search vector store
        results = retriever.search(query=query, top_k=top_k)
        
        return jsonify({
            'success': True,
            'query': query,
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error searching documents: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get system statistics"""
    try:
        stats = {
            'total_documents': ingestion_pipeline.get_document_count(),
            'total_chunks': retriever.get_chunk_count(),
            'vector_store_type': os.getenv('VECTOR_DB_TYPE'),
            'embedding_provider': os.getenv('EMBEDDING_PROVIDER')
        }
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting Flask application on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
