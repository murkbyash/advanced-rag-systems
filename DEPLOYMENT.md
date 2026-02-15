# 🚀 Deployment Guide

This guide covers deploying the Advanced RAG System to production environments.

## Table of Contents

1. [Local Development](#local-development)
2. [Docker Deployment](#docker-deployment)
3. [Cloud Deployment](#cloud-deployment)
4. [Performance Tuning](#performance-tuning)
5. [Monitoring & Logging](#monitoring--logging)
6. [Security Best Practices](#security-best-practices)

## Local Development

### Quick Setup

```bash
# Clone and setup
git clone https://github.com/yourusername/advanced-rag-system.git
cd advanced-rag-system
./setup.sh

# Configure environment
cp .env.example .env
nano .env  # Add your MISTRAL_API_KEY

# Start services
python api.py  # Terminal 1
streamlit run app.py  # Terminal 2
```

### Development Mode

Enable hot-reloading for development:

```bash
# API with auto-reload
uvicorn api:app --reload --host 0.0.0.0 --port 8000

# Streamlit with auto-reload (default)
streamlit run app.py
```

## Docker Deployment

### Single Container

Build and run a single container:

```bash
# Build
docker build -t advanced-rag-system .

# Run API only
docker run -d \
  --name rag-api \
  -p 8000:8000 \
  -e MISTRAL_API_KEY=your_key_here \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/chroma_db:/app/chroma_db \
  advanced-rag-system

# Run Streamlit only
docker run -d \
  --name rag-streamlit \
  -p 8501:8501 \
  -e API_BASE_URL=http://host.docker.internal:8000 \
  advanced-rag-system \
  streamlit run app.py --server.port=8501 --server.address=0.0.0.0
```

### Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

### Docker Compose Configuration

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - MISTRAL_API_KEY=${MISTRAL_API_KEY}
    volumes:
      - ./uploads:/app/uploads
      - ./chroma_db:/app/chroma_db
    command: uvicorn api:app --host 0.0.0.0 --port 8000
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  streamlit:
    build: .
    ports:
      - "8501:8501"
    environment:
      - API_BASE_URL=http://api:8000
    depends_on:
      - api
    command: streamlit run app.py --server.port=8501 --server.address=0.0.0.0
    restart: unless-stopped
```

## Cloud Deployment

### AWS (EC2)

**1. Launch EC2 Instance:**
- Instance Type: t3.medium or larger
- OS: Ubuntu 22.04 LTS
- Storage: 30GB+ SSD
- Security Group: Allow ports 8000, 8501

**2. Setup:**

```bash
# SSH into instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Clone repository
git clone https://github.com/yourusername/advanced-rag-system.git
cd advanced-rag-system

# Configure
cp .env.example .env
nano .env  # Add MISTRAL_API_KEY

# Deploy
docker-compose up -d
```

**3. Configure Nginx (Optional):**

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

### Google Cloud Platform (Cloud Run)

**1. Build and push image:**

```bash
# Set project
gcloud config set project YOUR_PROJECT_ID

# Build
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/rag-system

# Deploy API
gcloud run deploy rag-api \
  --image gcr.io/YOUR_PROJECT_ID/rag-system \
  --platform managed \
  --region us-central1 \
  --set-env-vars MISTRAL_API_KEY=your_key_here \
  --port 8000

# Deploy Streamlit
gcloud run deploy rag-streamlit \
  --image gcr.io/YOUR_PROJECT_ID/rag-system \
  --platform managed \
  --region us-central1 \
  --set-env-vars API_BASE_URL=https://rag-api-url \
  --port 8501 \
  --command streamlit \
  --args run,app.py,--server.port=8501,--server.address=0.0.0.0
```

### Azure (Container Instances)

```bash
# Create resource group
az group create --name rag-system-rg --location eastus

# Create container
az container create \
  --resource-group rag-system-rg \
  --name rag-api \
  --image your-registry/advanced-rag-system \
  --ports 8000 \
  --environment-variables MISTRAL_API_KEY=your_key_here \
  --cpu 2 \
  --memory 4

# Get IP
az container show \
  --resource-group rag-system-rg \
  --name rag-api \
  --query ipAddress.ip \
  --output tsv
```

### DigitalOcean (App Platform)

**1. Create `app.yaml`:**

```yaml
name: advanced-rag-system
services:
- name: api
  github:
    repo: yourusername/advanced-rag-system
    branch: main
  build_command: pip install -r requirements.txt
  run_command: uvicorn api:app --host 0.0.0.0 --port 8000
  envs:
  - key: MISTRAL_API_KEY
    value: ${MISTRAL_API_KEY}
  - key: PORT
    value: "8000"
  
- name: web
  github:
    repo: yourusername/advanced-rag-system
    branch: main
  build_command: pip install -r requirements.txt
  run_command: streamlit run app.py --server.port 8501
  envs:
  - key: API_BASE_URL
    value: ${api.PRIVATE_URL}
```

**2. Deploy:**

```bash
doctl apps create --spec app.yaml
```

## Performance Tuning

### Environment Variables

Optimize performance with these settings:

```bash
# .env
CHUNK_SIZE=1000              # Smaller = more precise, larger = more context
CHUNK_OVERLAP=200            # Higher = better context continuity
TOP_K_RESULTS=5              # More results = better coverage, slower
CACHE_TTL_SECONDS=3600       # Longer = more cache hits
USE_HYBRID_SEARCH=true       # Hybrid = better accuracy
MAX_TOKENS=1000              # LLM response length
TEMPERATURE=0.7              # Lower = more focused, higher = more creative
```

### Hardware Recommendations

**Minimum (Development):**
- CPU: 2 cores
- RAM: 4GB
- Storage: 10GB

**Recommended (Production):**
- CPU: 4+ cores
- RAM: 8GB+
- Storage: 50GB+ SSD
- GPU: Optional (for faster embedding)

**High-Performance:**
- CPU: 8+ cores
- RAM: 16GB+
- Storage: 100GB+ NVMe SSD
- GPU: NVIDIA T4 or better

### Scaling Strategies

**Vertical Scaling:**
- Increase instance size
- Add more RAM for larger vector stores
- Use faster CPUs

**Horizontal Scaling:**
- Load balance across multiple API instances
- Shared vector store (PostgreSQL with pgvector)
- Distributed caching (Redis cluster)

**Example Load Balancer Config (Nginx):**

```nginx
upstream rag_api {
    server api-1:8000;
    server api-2:8000;
    server api-3:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://rag_api;
    }
}
```

## Monitoring & Logging

### Application Logs

**View logs:**

```bash
# Docker Compose
docker-compose logs -f api
docker-compose logs -f streamlit

# Individual containers
docker logs -f rag-api
```

### Health Monitoring

**Health check endpoint:**

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "rag_engine": "initialized"
}
```

### Metrics Collection

**Install Prometheus:**

```yaml
# docker-compose.yml
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
```

**Prometheus config:**

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'rag-api'
    static_configs:
      - targets: ['api:8000']
```

### Logging Best Practices

1. **Use structured logging**
2. **Set appropriate log levels**
3. **Rotate logs** to prevent disk fill
4. **Centralize logs** (ELK stack, Splunk, etc.)
5. **Set up alerts** for errors

## Security Best Practices

### 1. Environment Variables

**Never commit `.env` to git:**

```bash
# .gitignore
.env
.env.local
.env.*.local
```

**Use secrets management:**
- AWS Secrets Manager
- Google Secret Manager
- Azure Key Vault
- HashiCorp Vault

### 2. API Security

**Add authentication:**

```python
# api.py
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.post("/query")
async def query_documents(
    request: QueryRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # Verify token
    if not verify_token(credentials.credentials):
        raise HTTPException(status_code=401, detail="Invalid token")
    # ... rest of endpoint
```

**Enable CORS selectively:**

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Not "*"
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

### 3. Rate Limiting

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/query")
@limiter.limit("10/minute")
async def query_documents(request: QueryRequest):
    # ... implementation
```

### 4. Input Validation

```python
from pydantic import validator, Field

class QueryRequest(BaseModel):
    question: str = Field(..., max_length=1000)
    
    @validator('question')
    def question_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError('Question cannot be empty')
        return v
```

### 5. HTTPS/TLS

**Use SSL certificates:**

```bash
# Let's Encrypt with Certbot
sudo certbot --nginx -d yourdomain.com
```

### 6. Network Security

**Firewall rules:**

```bash
# Allow only necessary ports
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable
```

### 7. Regular Updates

```bash
# Update dependencies
pip install --upgrade -r requirements.txt

# Update system
sudo apt update && sudo apt upgrade

# Update Docker images
docker-compose pull
docker-compose up -d
```

## Backup & Recovery

### Backup Vector Store

```bash
# Backup ChromaDB
tar -czf chroma_backup_$(date +%Y%m%d).tar.gz chroma_db/

# Backup to S3
aws s3 cp chroma_backup_*.tar.gz s3://your-bucket/backups/
```

### Restore

```bash
# Extract backup
tar -xzf chroma_backup_20240101.tar.gz

# Restart services
docker-compose restart
```

## Troubleshooting

### High Memory Usage

```bash
# Monitor memory
docker stats

# Reduce chunk size
CHUNK_SIZE=500

# Clear cache
curl -X POST http://localhost:8000/clear
```

### Slow Queries

1. Enable caching: `USE_HYBRID_SEARCH=true`
2. Reduce `TOP_K_RESULTS`
3. Optimize chunk size
4. Add more RAM
5. Use GPU for embeddings

### API Timeouts

```python
# Increase timeout in api.py
@app.post("/query")
async def query_documents(request: QueryRequest):
    # Add timeout handling
    import asyncio
    try:
        result = await asyncio.wait_for(
            rag_engine.query(request.question),
            timeout=30.0
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Query timeout")
```

## Support

For deployment issues:
1. Check logs: `docker-compose logs`
2. Verify configuration: `cat .env`
3. Test connectivity: `curl http://localhost:8000/health`
4. Review [README.md](README.md)
5. Create GitHub issue

---

**Need professional deployment support? Contact: your.email@example.com**
