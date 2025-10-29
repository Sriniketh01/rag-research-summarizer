# Deployment Guide - RAG Research Summarizer

## AWS Infrastructure Setup

### 1. AWS Account Prerequisites

```bash
# Install AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Configure AWS credentials
aws configure
# Enter: Access Key ID, Secret Access Key, Region (us-east-1), Output format (json)
```

### 2. Request Bedrock Model Access

1. Go to AWS Console → Bedrock → Model access
2. Request access to: `Claude 3 Sonnet` (or your preferred model)
3. Wait for approval (usually instant)

### 3. Create S3 Bucket

```bash
# Create bucket
aws s3 mb s3://rag-research-papers --region us-east-1

# Enable encryption
aws s3api put-bucket-encryption \
    --bucket rag-research-papers \
    --server-side-encryption-configuration '{
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]
    }'
```

### 4. Setup OpenSearch (Option A - AWS OpenSearch)

```bash
# Create OpenSearch domain (this may take 15-20 minutes)
aws opensearch create-domain \
    --domain-name rag-research-papers \
    --engine-version "OpenSearch_2.11" \
    --cluster-config InstanceType=t3.small.search,InstanceCount=1 \
    --ebs-options EBSEnabled=true,VolumeType=gp3,VolumeSize=10 \
    --access-policies '{
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"AWS": "*"},
            "Action": "es:*",
            "Resource": "arn:aws:es:us-east-1:*:domain/rag-research-papers/*"
        }]
    }'

# Get the endpoint
aws opensearch describe-domain --domain-name rag-research-papers \
    --query 'DomainStatus.Endpoint' --output text
```

### 4. Setup OpenSearch (Option B - Docker for Development)

```bash
# Already included in docker-compose.yml
docker-compose up opensearch -d
```

### 5. Setup Bedrock Agent

```bash
# Run the automated setup script
cd scripts
python setup_bedrock_agent.py
```

### 6. Configure Environment Variables

```bash
# Copy and edit the .env file
cp config/.env.example config/.env
nano config/.env  # Fill in all required values
```

## Local Development

### Quick Start

```bash
# 1. Install backend dependencies
cd backend
pip install -r requirements.txt

# 2. Install frontend dependencies
cd ../frontend
npm install

# 3. Start all services with Docker Compose
cd ..
docker-compose up --build
```

Access:
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- OpenSearch: http://localhost:9200

### Manual Start (Without Docker)

**Terminal 1 - Backend:**
```bash
cd backend
export FLASK_ENV=development
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
```

## AWS EC2 Deployment

### 1. Launch EC2 Instance

```bash
# Create security group
aws ec2 create-security-group \
    --group-name rag-app-sg \
    --description "Security group for RAG app"

# Add inbound rules
aws ec2 authorize-security-group-ingress \
    --group-name rag-app-sg \
    --protocol tcp --port 22 --cidr 0.0.0.0/0  # SSH
aws ec2 authorize-security-group-ingress \
    --group-name rag-app-sg \
    --protocol tcp --port 80 --cidr 0.0.0.0/0  # HTTP
aws ec2 authorize-security-group-ingress \
    --group-name rag-app-sg \
    --protocol tcp --port 443 --cidr 0.0.0.0/0 # HTTPS

# Launch instance (Ubuntu 22.04, t3.medium or larger recommended)
aws ec2 run-instances \
    --image-id ami-0c55b159cbfafe1f0 \
    --instance-type t3.medium \
    --key-name your-key-pair \
    --security-groups rag-app-sg \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=rag-app-server}]'
```

### 2. Connect and Setup EC2

```bash
# SSH into instance
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>

# Install Docker
sudo apt-get update
sudo apt-get install -y docker.io docker-compose
sudo usermod -aG docker ubuntu
newgrp docker

# Clone repository (or copy files)
git clone <your-repo-url>
cd rag-research-summarizer

# Configure environment
cp config/.env.example config/.env
nano config/.env  # Fill in AWS credentials and API keys

# Start application
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
```

### 3. Setup Nginx Reverse Proxy (Optional but Recommended)

```bash
# Install Nginx
sudo apt-get install -y nginx

# Create Nginx config
sudo nano /etc/nginx/sites-available/rag-app

# Add configuration:
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /api {
        proxy_pass http://localhost:5000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Enable site
sudo ln -s /etc/nginx/sites-available/rag-app /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 4. Setup SSL with Let's Encrypt

```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## AWS ECS Deployment (Production)

### 1. Create ECR Repositories

```bash
# Create repositories for frontend and backend
aws ecr create-repository --repository-name rag-backend
aws ecr create-repository --repository-name rag-frontend

# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com

# Build and push images
docker build -f Dockerfile.backend -t rag-backend .
docker tag rag-backend:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/rag-backend:latest
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/rag-backend:latest

docker build -f Dockerfile.frontend -t rag-frontend .
docker tag rag-frontend:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/rag-frontend:latest
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/rag-frontend:latest
```

### 2. Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name rag-cluster
```

### 3. Create Task Definitions and Services

Use the AWS Console or create task definition JSON files and deploy using:
```bash
aws ecs register-task-definition --cli-input-json file://task-definition.json
aws ecs create-service --cluster rag-cluster --service-name rag-service --task-definition rag-task
```

## Data Ingestion

### Ingest Sample Papers

```bash
# Place PDF files in data/sample_papers/
python scripts/ingest_papers.py --source data/sample_papers/

# Or download from arXiv
mkdir -p data/sample_papers
cd data/sample_papers
# Download papers manually or use arXiv API
```

## Testing

```bash
# Run test queries
python scripts/test_queries.py

# Test specific query
python scripts/test_queries.py --query "Tell me about transformers"

# Test without web search
python scripts/test_queries.py --no-web

# Backend API tests
cd backend
pytest tests/
```

## Monitoring and Logs

```bash
# Docker logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Check system stats
docker stats

# AWS CloudWatch (for ECS)
aws logs tail /ecs/rag-backend --follow
```

## Troubleshooting

### Issue: Bedrock Access Denied
- Verify model access is granted in AWS Console
- Check IAM permissions include `bedrock:InvokeModel`

### Issue: OpenSearch Connection Failed
- Verify security group allows inbound traffic
- Check OpenSearch domain is active
- Verify credentials in .env

### Issue: S3 Upload Failed
- Check bucket exists and is accessible
- Verify AWS credentials have S3 permissions
- Check bucket policy allows uploads

### Issue: Vector Store Empty
- Run ingestion script to add documents
- Verify documents were processed successfully
- Check OpenSearch/Pinecone index exists

## Performance Optimization

1. **Increase embedding batch size** for faster indexing
2. **Use OpenSearch replicas** for production
3. **Enable CloudFront CDN** for frontend
4. **Use ElastiCache** for API response caching
5. **Implement request queuing** for high load

## Cost Optimization

- Use Spot Instances for EC2
- Right-size OpenSearch domain
- Implement request throttling
- Use S3 lifecycle policies for old documents
- Monitor Bedrock usage (charges per token)

## Security Best Practices

1. Never commit .env file to version control
2. Use IAM roles instead of access keys when possible
3. Enable MFA for AWS account
4. Regularly rotate API keys
5. Use VPC for OpenSearch in production
6. Enable S3 bucket versioning and logging
7. Implement rate limiting on API endpoints

## Scaling Recommendations

- **<1000 documents**: Single EC2 instance
- **1000-10000 documents**: Auto-scaling group + Load balancer
- **>10000 documents**: ECS/EKS cluster + managed OpenSearch

---

**Support**: For issues, check the main README.md or create an issue in the repository.
