# ⚡ QUICK START - Get Running in 30 Minutes

This guide gets you running locally ASAP. For full deployment, see DEPLOYMENT.md.

## Prerequisites (5 minutes)

```bash
# 1. Install Python 3.9+
python --version

# 2. Install Node.js 16+
node --version

# 3. Install Docker (optional but recommended)
docker --version

# 4. Sign up for accounts:
# - AWS Account (free tier)
# - OpenAI account (for embeddings)
# - SerpAPI account (free 100 searches/month)
```

## Step 1: AWS Setup (10 minutes)

```bash
# Install AWS CLI
pip install awscli

# Configure credentials
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter: us-east-1
# Enter: json

# Request Bedrock access
# Go to: AWS Console → Bedrock → Model access
# Click "Request model access" → Select Claude 3 Sonnet
# Wait for approval (usually instant)

# Create S3 bucket
aws s3 mb s3://rag-research-papers-YOUR-NAME
```

## Step 2: Get API Keys (5 minutes)

1. **OpenAI API Key**
   - Go to https://platform.openai.com/api-keys
   - Create new key
   - Copy it

2. **SerpAPI Key**
   - Go to https://serpapi.com/users/sign_up
   - Sign up (free tier: 100 searches/month)
   - Copy API key from dashboard

## Step 3: Configure Project (5 minutes)

```bash
# Navigate to project
cd rag-research-summarizer

# Copy environment template
cp config/.env.example config/.env

# Edit configuration
nano config/.env
# OR use any text editor

# Fill in these REQUIRED fields:
AWS_ACCESS_KEY_ID=your_key_here
AWS_SECRET_ACCESS_KEY=your_secret_here
S3_BUCKET_NAME=rag-research-papers-YOUR-NAME
OPENAI_API_KEY=your_openai_key_here
SERPAPI_API_KEY=your_serpapi_key_here

# Optional but recommended:
OPENSEARCH_ENDPOINT=localhost:9200  # if using Docker
# Leave Bedrock Agent IDs blank for now
```

## Step 4: Start with Docker (5 minutes)

```bash
# Start OpenSearch and backend
docker-compose up -d opensearch backend

# Wait 30 seconds for OpenSearch to start
sleep 30

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

**Access backend:** http://localhost:5000/health

## Step 5: Start Frontend (5 minutes)

```bash
# In a new terminal
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm start
```

**Access app:** http://localhost:3000

## Step 6: Test It! (5 minutes)

### Option A: Upload a Document

1. Go to http://localhost:3000
2. Click "Upload Documents" tab
3. Drag a PDF file or click to select
4. Wait for "Document uploaded and processed successfully"

### Option B: Try a Query

1. Click "Query Research" tab
2. Enter: "What is retrieval augmented generation?"
3. Toggle sources on/off to see the difference
4. Click "Search"

## 🎉 Success!

If you see results with citations, you're done! 

## Common Issues & Fixes

### "Cannot connect to OpenSearch"
```bash
# Check if OpenSearch is running
docker-compose ps

# Restart it
docker-compose restart opensearch

# Wait 30 seconds then try again
```

### "AWS credentials not found"
```bash
# Verify AWS CLI is configured
aws sts get-caller-identity

# If error, run:
aws configure
```

### "Bedrock access denied"
- Go to AWS Console → Bedrock → Model access
- Ensure Claude 3 Sonnet is enabled
- Wait 5 minutes and try again

### "OpenAI rate limit"
- You hit the free tier limit
- Wait an hour or upgrade your plan

## What's Next?

### Now that it works locally:

1. **Set up Bedrock Agent** (Optional but recommended)
   ```bash
   python scripts/setup_bedrock_agent.py
   ```

2. **Add more documents**
   ```bash
   # Place PDFs in data/sample_papers/
   python scripts/ingest_papers.py --source data/sample_papers/
   ```

3. **Deploy to AWS**
   - See DEPLOYMENT.md for EC2 deployment
   - See CHECKLIST.md for team timeline

4. **Customize**
   - Edit prompts in `backend/agent/bedrock_agent.py`
   - Adjust chunk size in `.env`
   - Change UI styling in `frontend/src/`

## Development Tips

```bash
# Watch backend logs
docker-compose logs -f backend

# Restart backend after code changes
docker-compose restart backend

# Frontend auto-reloads on save (no restart needed)

# Run tests
python scripts/test_queries.py
```

## Stopping Everything

```bash
# Stop all services
docker-compose down

# Stop and remove data
docker-compose down -v
```

## Need Help?

1. Check error logs: `docker-compose logs backend`
2. Verify `.env` file has all required keys
3. See DEPLOYMENT.md troubleshooting section
4. Check README.md for detailed explanations

---

**You're now running a production-grade RAG system locally!** 🎊

Next step: Follow CHECKLIST.md for the full 6-week implementation plan.
