# Oriane Search API

**Author**: Alex Colls  
**Version**: 0.9.0  
**Description**: FastAPI-based search and content management system with vector embeddings

## Overview

Oriane Search API is a modern search system that combines:
- 🔍 **Vector Search** - Semantic search using Qdrant vector database
- 📁 **Content Management** - Image/video upload and processing 
- ☁️ **Cloud Storage** - AWS S3 integration for media storage
- 🚀 **Async Processing** - Celery background tasks for heavy operations

## Architecture

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────┐
│   FastAPI       │    │    Redis     │    │   Qdrant    │
│   - REST API    │◄──►│ - Cache      │    │ - Vectors   │ 
│   - Auth        │    │ - Celery     │    │ - Search    │
│   - Validation  │    │ - Sessions   │    │ - Index     │
└─────────────────┘    └──────────────┘    └─────────────┘
         │
         ▼
┌─────────────────┐    
│   AWS S3        │    
│ - Videos        │    
│ - Frames        │    
│ - Documents     │    
└─────────────────┘    
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local development)

### Setup

1. **Clone and configure**:
   ```bash
   git clone <repository>
   cd OrianeSearch-fastapi
   cp .env.example .env
   # Edit .env with your settings
   ```

2. **Start services**:
   ```bash
   docker-compose up -d
   ```

3. **Verify setup**:
   ```bash
   curl http://localhost:8000/health
   ```

### Development Setup

For development with hot reload:
```bash
# Start development services
docker-compose --profile dev up -d

# Development API runs on port 8001
curl http://localhost:8001/health
```

## Storage Configuration

### Temporary Storage (Default)
- **Redis**: Cache and task queue data (temporary)
- **Qdrant**: Vector embeddings and search index (temporary)
- **Logs**: Persistent on host machine

### Production Storage
- **AWS S3**: All media files (videos, images, documents)
- **Qdrant Cloud**: Production vector database (configured via QDRANT_URL)

### Clean Restart
To reset all temporary data:
```bash
./scripts/cleanup-volumes.sh
```

## API Endpoints (Priority Order)

### 🔍 Semantic Search (Priority 1)
Core AI-powered search functionality with multimodal capabilities:
- `POST /api/v1/search/image` - **🔍 Search by Image** - Upload an image and find visually similar content using AI-powered vector search
- `POST /api/v1/search/text` - **📝 Search by Text** - Search for content using natural language queries with semantic understanding

### 📤 Content Upload (Priority 2)
Smart content management with AI processing and cloud storage:
- `POST /api/v1/add/image/{user_id}` - **📸 Upload Single Image** - Upload and process an image with AI-powered feature extraction and cloud storage
- `POST /api/v1/add/image/batch/{user_id}` - **📸📸 Batch Upload Images** - Upload multiple images simultaneously with parallel processing and detailed results
- `POST /api/v1/add/video/{user_id}` - **🎬 Upload & Process Video** - Upload video files with automatic frame extraction, AI analysis, and searchable indexing

### 🔍 Content Search (Priority 3)
User-specific content discovery and management:
- `POST /api/v1/user/search-by-image` - Search user's uploaded content by image similarity
- `POST /api/v1/user/search-by-video` - Search user's video content by frame analysis

### 🧠 Embeddings (Priority 4)
Direct access to AI embedding generation and retrieval:
- `POST /api/v1/embeddings/` - Retrieve vector embeddings from specified collection
- `POST /api/v1/embeddings/text` - Generate vector embeddings from text using AI-powered text encoding
- `POST /api/v1/embeddings/image` - Generate vector embeddings from images using AI-powered image encoding

### 📋 Content Management (Priority 5)
Basic content listing and management:
- `GET /api/v1/content/` - List available content
- `GET /api/v1/user/{user_id}/content` - User-specific content listing

### Authentication & Security
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh tokens
- `GET /api/v1/auth/me` - Current user info

### System Health & Monitoring
- `GET /health` - Basic health check
- `GET /ready` - Kubernetes readiness probe
- `GET /api/v1/health/detailed` - Detailed system status with components
- `GET /api/v1/metrics` - Prometheus metrics for monitoring

## Configuration

Key environment variables:

### Application
```env
PROJECT_NAME="Oriane Search API"
VERSION=0.9.0
DEBUG=true
HOST=0.0.0.0
PORT=8000
```

### Security
```env
SECRET_KEY=your-secret-key
API_KEY=your-api-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### Services
```env
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://qdrant.admin.oriane.xyz:6333/
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
```

## Development

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run locally (services still need Docker)
docker-compose up -d redis qdrant
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Testing
```bash
# Run tests
python3 -m pytest tests/

# With coverage
python3 -m pytest --cov=app tests/
```

### Code Style
```bash
# Format code
black app/
isort app/

# Lint code  
flake8 app/
```

## Monitoring

### Health Checks
- **Basic**: `GET /health`
- **Detailed**: `GET /api/v1/health/detailed`
- **Metrics**: `GET /api/v1/metrics`

### Docker Health
```bash
docker-compose ps
docker-compose logs api
```

### Prometheus (Optional)
```bash
# Start monitoring
docker-compose --profile monitoring up -d

# Access Prometheus
open http://localhost:9090
```

## Deployment

### Docker Production
```bash
# Build production image
docker-compose -f docker-compose.yml up -d

# Check status
docker-compose ps
```

### Environment-Specific Configs
- **Development**: `.env` with `DEBUG=true`
- **Production**: Override with secure values, `DEBUG=false`

## Troubleshooting

### Common Issues

1. **Services won't start**:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

2. **Port conflicts**:
   - Change ports in `docker-compose.yml`
   - Or stop conflicting services

3. **Storage issues**:
   ```bash
   ./scripts/cleanup-volumes.sh
   ```

4. **API not responding**:
   ```bash
   docker-compose logs api
   ```

### Logs
```bash
# View all logs
docker-compose logs

# Specific service
docker-compose logs api
docker-compose logs redis
docker-compose logs qdrant
```

## Support

For issues and questions:
1. Check logs: `docker-compose logs`
2. Verify configuration: `.env` file
3. Test connectivity: `curl http://localhost:8000/health`
4. Clean restart: `./scripts/cleanup-volumes.sh`
