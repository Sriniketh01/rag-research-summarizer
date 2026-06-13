# Cloud-Based RAG Research Summarizer

An intelligent research assistant that synthesizes information from academic papers (arXiv) and real-time web sources using AWS Bedrock Agents and RAG architecture.

## 🎯 Project Overview

This system addresses information overload in academic research by:
- **Dual-Source Retrieval**: Combining static knowledge (arXiv papers) with dynamic web search
- **Agentic RAG**: AWS Bedrock Agent autonomously orchestrates retrieval and synthesis
- **Citation-Backed Summaries**: Every response includes proper citations from both sources

## 🏗️ Architecture

```
User Query → Bedrock Agent → [Vector Store (arXiv) + Web Search API]
                           ↓
              Synthesis & Citation → User Response
```

### Components
1. **Frontend**: React/Streamlit UI for queries and document upload
2. **Backend**: Python Flask/FastAPI for API management
3. **AWS Bedrock Agent**: Core orchestration and LLM generation
4. **Vector Store**: Amazon OpenSearch/Pinecone for document embeddings
5. **Storage**: Amazon S3 for document storage
6. **Web Search**: SerpAPI/Tavily for real-time information

## 📋 Prerequisites

### AWS Account Setup
- AWS Account with appropriate permissions
- AWS CLI configured (`aws configure`)
- Access to AWS Bedrock (request access if needed)

### Required API Keys
- AWS credentials (Access Key ID, Secret Access Key)
- SerpAPI or Tavily API key for web search
- OpenAI API key (for embeddings) or use AWS Bedrock embeddings

### Local Development
- Python 3.9+
- Docker & Docker Compose
- Node.js 16+ (for React frontend)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Install Python dependencies
cd backend
pip install -r requirements.txt

# Install frontend dependencies
cd ../frontend
npm install
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp config/.env.example config/.env
```

Required environment variables:
```
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=rag-research-papers
SERPAPI_API_KEY=your_serpapi_key
OPENAI_API_KEY=your_openai_key  # or use Bedrock embeddings
VECTOR_DB_TYPE=opensearch  # or pinecone
```

### 3. Deploy Infrastructure

```bash
# Create S3 bucket
aws s3 mb s3://rag-research-papers

# Deploy OpenSearch cluster (or use Pinecone)
cd infrastructure
terraform init
terraform apply
```

### 4. Run Locally

```bash
# Start backend
cd backend
python app.py

# Start frontend (new terminal)
cd frontend
npm start
```

### 5. Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build
```

## 📁 Project Structure

```
rag-research-summarizer/
├── backend/
│   ├── app.py                    # Main Flask/FastAPI application
│   ├── agent/
│   │   ├── bedrock_agent.py      # AWS Bedrock Agent configuration
│   │   └── tools.py              # Web search and vector store tools
│   ├── document_processor/
│   │   ├── ingestion.py          # S3 upload and document handling
│   │   ├── chunking.py           # Text chunking strategies
│   │   └── embeddings.py         # Document embedding generation
│   ├── vector_store/
│   │   ├── opensearch_client.py  # OpenSearch operations
│   │   └── pinecone_client.py    # Pinecone alternative
│   ├── retrieval/
│   │   └── retriever.py          # RAG retrieval logic
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── QueryInterface.jsx
│   │   │   ├── DocumentUpload.jsx
│   │   │   └── ResultDisplay.jsx
│   │   ├── App.jsx
│   │   └── index.js
│   └── package.json
├── infrastructure/
│   ├── terraform/
│   │   ├── main.tf              # AWS infrastructure
│   │   ├── opensearch.tf        # OpenSearch cluster
│   │   └── s3.tf                # S3 bucket configuration
│   └── cloudformation/          # Alternative CloudFormation templates
├── data/
│   └── sample_papers/           # Sample arXiv papers for testing
├── scripts/
│   ├── setup_bedrock_agent.py   # Automated Bedrock Agent setup
│   ├── ingest_papers.py         # Bulk paper ingestion
│   └── test_queries.py          # Testing script
├── config/
│   └── .env.example             # Environment template
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
└── README.md
```

## 🔧 Implementation Steps

### Phase 1: Data Ingestion & Vector Store (Week 1-2)

**Assigned to: Vishwa, Jayanth**

1. Set up S3 bucket for document storage
2. Implement document upload API endpoint
3. Create chunking strategy (overlap, size optimization)
4. Generate embeddings (OpenAI or Bedrock)
5. Index documents in OpenSearch/Pinecone
6. Test retrieval quality

**Key Files to Implement:**
- `backend/document_processor/ingestion.py`
- `backend/document_processor/chunking.py`
- `backend/document_processor/embeddings.py`
- `backend/vector_store/opensearch_client.py`

### Phase 2: Bedrock Agent & RAG Logic (Week 2-3)

**Assigned to: Sriniketh, Sagar**

1. Configure AWS Bedrock Agent
2. Define agent instructions and tool specifications
3. Implement web search tool (SerpAPI/Tavily)
4. Implement vector store retrieval tool
5. Configure prompt templates for synthesis
6. Test agent orchestration

**Key Files to Implement:**
- `backend/agent/bedrock_agent.py`
- `backend/agent/tools.py`
- `scripts/setup_bedrock_agent.py`

### Phase 3: Frontend Development (Week 3-4)

**Assigned to: Sriniketh, Jayanth**

1. Create React/Streamlit interface
2. Implement query input component
3. Build document upload with S3 integration
4. Design result display with citations
5. Add loading states and error handling
6. Style and UX refinement

**Key Files to Implement:**
- `frontend/src/components/QueryInterface.jsx`
- `frontend/src/components/DocumentUpload.jsx`
- `frontend/src/components/ResultDisplay.jsx`

### Phase 4: Deployment & Infrastructure (Week 4-5)

**Assigned to: Nigar, Sagar, Sriniketh**

1. Create Dockerfiles for backend and frontend
2. Write docker-compose.yml for local testing
3. Set up AWS EC2 instance or ECS cluster
4. Configure security groups and IAM roles
5. Deploy and test on cloud
6. Set up monitoring and logging

**Key Files to Implement:**
- `Dockerfile.backend`
- `Dockerfile.frontend`
- `docker-compose.yml`
- `infrastructure/terraform/main.tf`

### Phase 5: Testing & Evaluation (Week 5-6)

**Assigned to: All team members**

1. Create test queries spanning different topics
2. Evaluate retrieval accuracy (relevance)
3. Assess summarization quality
4. Verify citation accuracy
5. Test edge cases and error scenarios
6. Performance and load testing

**Key Files to Implement:**
- `scripts/test_queries.py`
- `backend/tests/test_retrieval.py`
- `backend/tests/test_agent.py`

## 🧪 Testing

```bash
# Run backend tests
cd backend
pytest tests/

# Test document ingestion
python scripts/ingest_papers.py --source data/sample_papers/

# Test queries
python scripts/test_queries.py --query "Tell me about Mistral"
```

## 📊 Evaluation Metrics

1. **Retrieval Quality**
   - Precision@K for document retrieval
   - Relevance scoring of retrieved chunks

2. **Summarization Accuracy**
   - Factual consistency with sources
   - Completeness of information

3. **Citation Quality**
   - Accuracy of citations
   - Proper attribution to sources

4. **System Performance**
   - Response time
   - Concurrent user handling

## 🔐 Security Considerations

- S3 bucket encryption at rest
- Secure API key management (AWS Secrets Manager)
- IAM roles with least privilege
- Input validation and sanitization
- Rate limiting on API endpoints

## 🐛 Troubleshooting

### Common Issues

**Bedrock Access Denied**
- Request access to AWS Bedrock models in your region
- Ensure IAM role has bedrock:InvokeModel permission

**OpenSearch Connection Failed**
- Check security group rules
- Verify VPC configuration
- Confirm credentials

**Vector Store Empty Results**
- Verify documents were indexed successfully
- Check embedding dimensions match
- Test with simple queries first

## 📚 Resources

- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [LangChain RAG Guide](https://python.langchain.com/docs/use_cases/question_answering/)
- [OpenSearch Vector Search](https://opensearch.org/docs/latest/search-plugins/knn/index/)
- [arXiv API](https://info.arxiv.org/help/api/index.html)

## 🤝 Contributing

Team members should:
1. Create feature branches for their work
2. Submit pull requests for review
3. Follow code style guidelines (PEP 8 for Python)
4. Write tests for new features
5. Update documentation

## 📝 License

MIT License - Academic project for educational purposes

## 👥 Team

- Nigar Aliyeva
- Sagar Maheshwari
- Sriniketh Shankar
- Jayanth Bhansali
- Vishwa Patel

---

**Next Steps**: Follow the implementation phases above. Start with Phase 1 (Data Ingestion) and proceed sequentially. Each phase builds on the previous one.
