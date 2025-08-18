# OrianeSearch FastAPI

**Author: Alex Colls**

A production-ready FastAPI application providing AI-powered search capabilities through vector embeddings, image/video processing, and multimodal content search functionality.

---

## Documentation

- [Setup Guide](SETUP.md) - Comprehensive installation and setup instructions
- [Testing Guide](tests/TESTING.md) - Testing framework and guidelines

## 🏗️ Project Structure

```
OrianeSearch-fastapi/
├── app/                          # Main application code
│   ├── api/                      # API layer
│   │   ├── endpoints/            # Health check endpoints
│   │   └── routes/               # Main API routes
│   │       ├── add_content.py    # Content upload endpoints
│   │       ├── search.py         # Search endpoints
│   │       ├── user_content.py   # User content management
│   │       ├── embeddings.py     # Embedding operations
│   │       └── content.py        # Content management
│   ├── core/                     # Core configuration and services
│   ├── middleware/               # Security and monitoring middleware
│   ├── models/                   # Pydantic models
│   ├── services/                 # Business logic services
│   └── tasks/                    # Celery background tasks
├── extraction_sdk/               # Oriane Extraction SDK
├── tests/                        # Test suite
├── config/                       # Configuration files
├── docker-compose.yml            # Docker services
└── requirements.txt              # Python dependencies
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+ (3.9+ recommended)
- Docker and Docker Compose (optional)
- Redis (for Celery tasks)
- Qdrant vector database
- AWS S3 access (or compatible object storage)

### Local Development

#### Option 1: Automated Setup (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd OrianeSearch-fastapi

# Run the setup script (if available)
./install.sh

# Or use the simple installation
./install_simple.sh
```

#### Option 2: Manual Setup

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 3. Install SDK dependencies
./scripts/install_sdk.sh

# 4. Set up environment configuration
cp .env.example .env  # Create if it doesn't exist
mkdir -p logs config

# 5. Edit .env with your configuration
nano .env
```

#### Option 3: Quick Development Start

```bash
# Start development server (handles setup automatically)
./run.sh
```

### Access the Application

- API: http://localhost:8000
- Interactive API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

### Docker Development

```bash
# Start all services
./run-docker.sh

# Or start development profile
./run-docker.sh dev

# Access services
# - API: http://localhost:8000
# - Dev API: http://localhost:8001 (dev profile)
# - Qdrant: http://localhost:6335
```

## 🔧 Environment Configuration

Create a `.env` file in the project root with the following configuration:

```env
# Core Configuration
PROJECT_NAME="OrianeSearch FastAPI"
DEBUG=true
HOST=0.0.0.0
PORT=8000
API_KEY=your-api-key-here

# Vector Database (Qdrant)
QDRANT_URL=http://localhost:6333
QDRANT_KEY=your-qdrant-key

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# AWS S3 Configuration
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
AWS_S3_BUCKET_NAME=your-bucket-name

# Celery Background Tasks
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# AI/ML Configuration
EMBEDDING_MODEL=jinaai/jina-clip-v2
EMBEDDING_DIMENSION=512
EMBEDDING_BATCH_SIZE=32
MODEL_OUTPUT_DIM=512

# Search Configuration
SEARCH_TOP_K=10
SEARCH_SCORE_THRESHOLD=0.7

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## 🛠️ Development Tools

### Available Scripts

| Script           | Purpose                        | Usage                                                     |
| ---------------- | ------------------------------ | --------------------------------------------------------- |
| `run.sh`         | Start local development server | `./run.sh`                                                |
| `run-docker.sh`  | Docker container management    | `./run-docker.sh [build\|dev\|stop\|logs\|status\|clean]` |
| `run-tests.sh`   | Comprehensive API testing      | `./run-tests.sh`                                          |
| `simple-test.sh` | Quick API health tests         | `./simple-test.sh`                                        |

### Code Quality

The project uses the following tools (configured in `pyproject.toml`):

- **Black**: Code formatting
- **isort**: Import sorting
- **flake8**: Linting
- **mypy**: Type checking

## 📊 API Documentation

### Swagger/OpenAPI Access

The API provides interactive documentation through Swagger UI and ReDoc:

- **Swagger UI**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json
- **Redirects**: `/docs` and `/api/docs` automatically redirect to the main docs

### API Endpoints Overview

#### Health & Monitoring

- `GET /health` - Basic health check with uptime and component status
- `GET /ready` - Readiness probe for Kubernetes deployments
- `GET /api/v1/health/detailed` - Comprehensive health diagnostics
- `GET /api/v1/metrics` - Prometheus metrics for monitoring

### API Endpoints (Priority Order)

#### 🔍 Semantic Search (Priority 1)

Core AI-powered search functionality with multimodal capabilities:

- `POST /api/v1/search/image` - **🔍 Search by Image** - Upload an image and find visually similar content using AI-powered vector search
- `POST /api/v1/search/text` - **📝 Search by Text** - Search for content using natural language queries with semantic understanding

#### 📤 Content Upload (Priority 2)

Smart content management with AI processing and cloud storage:

- `POST /api/v1/add/image/{user_id}` - **📸 Upload Single Image** - Upload and process an image with AI-powered feature extraction and cloud storage
- `POST /api/v1/add/image/batch/{user_id}` - **📸📸 Batch Upload Images** - Upload multiple images simultaneously with parallel processing and detailed results
- `POST /api/v1/add/video/{user_id}` - **🎬 Upload & Process Video** - Upload video files with automatic frame extraction, AI analysis, and searchable indexing

#### 🔍 Content Search (Priority 3)

User-specific content discovery and management:

- `POST /api/v1/user/search-by-image` - Search user's uploaded content by image similarity
- `POST /api/v1/user/search-by-video` - Search user's video content by frame analysis

#### 🧠 Embeddings (Priority 4)

Direct access to AI embedding generation and retrieval:

- `POST /api/v1/embeddings/` - Retrieve vector embeddings from specified collection
- `POST /api/v1/embeddings/text` - Generate vector embeddings from text using AI-powered text encoding
- `POST /api/v1/embeddings/image` - Generate vector embeddings from images using AI-powered image encoding

#### 📋 Content Management

General content operations:

- Various content management endpoints for organizing and retrieving content

### Authentication

All API endpoints (except health checks) require API key authentication:

```bash
curl -H "X-API-Key: YOUR_API_KEY" \
  "http://localhost:8000/api/v1/search/text"
```

Set your API key in the `.env` file:

```env
API_KEY=your-secure-api-key-here
```

### API Usage Examples

#### 1. Upload an Image

```bash
curl -X POST "http://localhost:8000/api/v1/add/image/user123" \
  -H "X-API-Key: YOUR_API_KEY" \
  -F "file=@/path/to/image.jpg"
```

**Response:**

```json
{
  "message": "Image uploaded and processed successfully.",
  "image_id": "550e8400-e29b-41d4-a716-446655440000",
  "image_url": "https://bucket.s3.amazonaws.com/users/user123/img/550e8400-e29b-41d4-a716-446655440000.png",
  "status": "stored"
}
```

#### 2. Search by Image

```bash
curl -X POST "http://localhost:8000/api/v1/search/image?limit=5" \
  -H "X-API-Key: YOUR_API_KEY" \
  -F "file=@/path/to/query_image.jpg"
```

**Response:**

```json
[
  {
    "id": "frame_001",
    "score": 0.95,
    "metadata": {
      "video_id": "video_123",
      "timestamp": "00:01:30",
      "s3_url": "https://bucket.s3.amazonaws.com/frames/frame_001.jpg"
    }
  }
]
```

#### 3. Search by Text

```bash
curl -X POST "http://localhost:8000/api/v1/search/text" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "person walking in the park",
    "limit": 10
  }'
```

**Response:**

```json
[
  {
    "id": "frame_042",
    "score": 0.87,
    "content_type": "text",
    "metadata": {
      "description": "Person walking through a sunny park",
      "video_id": "video_456",
      "timestamp": "00:02:15"
    }
  }
]
```

#### 4. Upload Video for Processing

```bash
curl -X POST "http://localhost:8000/api/v1/add/video/user123" \
  -H "X-API-Key: YOUR_API_KEY" \
  -F "file=@/path/to/video.mp4"
```

**Response:**

```json
{
  "message": "Video uploaded and processed successfully.",
  "video_id": "550e8400-e29b-41d4-a716-446655440001",
  "video_url": "https://bucket.s3.amazonaws.com/users/user123/vid/550e8400-e29b-41d4-a716-446655440001.mp4",
  "status": "processed",
  "processing_details": {
    "frames_extracted": 150,
    "frames_uploaded": 150,
    "embeddings_stored": 150
  }
}
```

### Error Handling

All endpoints return consistent error responses:

```json
{
  "success": false,
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid input parameters",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Rate Limiting

API endpoints are rate-limited:

- Default: 100 requests per minute per IP
- Configurable via `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS` environment variables

## 🗄️ Database & Storage

### Vector Database (Qdrant)

Used for storing and searching vector embeddings:

- **Collections**: `user_images`, `user_videos`, `watched_frames`, `user_frames`
- **Vector Size**: 512 dimensions (configurable via `EMBEDDING_DIMENSION`)
- **Distance Metric**: Cosine similarity
- **Model**: jinaai/jina-clip-v2 (configurable via `EMBEDDING_MODEL`)

### Object Storage (AWS S3)

Stores uploaded images, videos, and extracted frames:

- **Structure**: `users/{user_id}/img/` and `users/{user_id}/vid/`
- **Formats**: PNG for images, MP4 for videos
- **Access**: Pre-signed URLs for secure access
- **Configuration**: Set via `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_BUCKET_NAME`

### Background Task Queue (Celery + Redis)

Handles asynchronous processing:

- **Broker**: Redis (configurable via `REDIS_URL`)
- **Video processing**: Frame extraction and embedding generation
- **Batch operations**: Bulk image processing
- **Cleanup tasks**: Temporary file management

### Redis Cache

Used for caching and as Celery message broker:

- **URL**: Configurable via `REDIS_URL` or individual `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`
- **Use cases**: Session storage, task queues, caching

## 📦 Dependencies

### Core Dependencies

- **FastAPI** (0.104.1): Modern, fast web framework
- **Uvicorn** (0.24.0): ASGI server with standard extras
- **Pydantic** (2.5.0): Data validation using Python type annotations
- **Pydantic Settings** (2.1.0): Settings management

### AI/ML Dependencies

- **Oriane Extraction SDK**: Custom SDK for image/video processing and embeddings
- **Qdrant Client** (1.7.0): Vector database client
- **Pillow** (10.1.0): Image processing

### Infrastructure Dependencies

- **Redis** (4.6.0): Caching and message broker
- **Celery** (5.3.4): Distributed task queue
- **Boto3** (1.34.0): AWS SDK for S3 storage

### Development Dependencies

- **pytest** (7.4.3): Testing framework with async support
- **black** (23.11.0): Code formatter
- **isort** (5.12.0): Import sorter
- **flake8** (6.1.0): Code linter
- **mypy** (1.7.1): Type checking

### Monitoring Dependencies

- **structlog** (23.2.0): Structured logging
- **prometheus-client** (0.19.0): Metrics collection
- **slowapi** (0.1.9): Rate limiting

## 🔐 Security Features

- **API Key Authentication**: X-API-Key header authentication
- **CORS Configuration**: Configurable cross-origin resource sharing
- **Rate Limiting**: Configurable request rate limiting
- **Input Validation**: Comprehensive validation with Pydantic
- **Security Headers**: Custom security middleware
- **Environment-based Configuration**: Secure credential management

## 📈 Production Deployment

### Docker Production

```bash
# Build and run production container
docker-compose up -d

# Or build manually
docker build -t orianesearch-fastapi .
docker run -p 8000:8000 orianesearch-fastapi
```

### Docker Services

The `docker-compose.yml` includes:

- **API**: Main FastAPI application
- **Redis**: Message broker and cache
- **Qdrant**: Vector database
- **Celery Worker**: Background task processing
- **Celery Beat**: Scheduled tasks
- **Prometheus**: Metrics collection (optional)

### Kubernetes Deployment

Kubernetes manifests are available in the `kubernetes/` directory:

- Deployment configurations
- Service definitions
- ConfigMaps and Secrets
- Horizontal Pod Autoscaler (HPA)
- Ingress configuration

### Environment Variables for Production

```env
# Production settings
DEBUG=false
ENVIRONMENT=production
API_KEY=your-secure-api-key

# Database URLs
REDIS_URL=redis://your-redis-host:6379/0
QDRANT_URL=http://your-qdrant-host:6333

# AWS Configuration
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_S3_BUCKET_NAME=your-production-bucket
```

## 🧪 Testing

### Running Tests

```bash
# Quick health tests
./simple-test.sh

# Comprehensive API tests
./run-tests.sh

# Or run with verbose output
./run-tests.sh -v
```

### Test Structure

```
tests/
├── unit/                    # Unit tests for services
├── integration/             # API endpoint tests
├── assets/                  # Test images and videos
│   ├── images/             # Sample images for testing
│   └── videos/             # Sample videos for testing
├── fixtures/               # Test fixtures and utilities
└── TESTING.md              # Detailed testing guide
```

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

### Development Workflow

1. **Fork and clone the repository**
2. **Set up development environment**
   ```bash
   ./install.sh  # or ./install_simple.sh
   ```
3. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. **Make your changes following the code style guidelines**
5. **Run tests and quality checks**
   ```bash
   ./run-tests.sh
   ```
6. **Commit and push your changes**
7. **Submit a pull request**

### Code Style Guidelines

- **Python**: Follow PEP 8, use type hints
- **Formatting**: Black, isort, flake8 (configured in `pyproject.toml`)
- **Docstrings**: Google-style docstrings for all public functions
- **Error Handling**: Use specific exception types
- **Logging**: Use structured logging with appropriate levels

### Commit Message Format

Use conventional commits:

- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `style:` for formatting changes
- `refactor:` for code refactoring
- `test:` for adding tests
- `chore:` for maintenance tasks

## 📄 License

This project is licensed under the MIT License.

---

## 🚀 Getting Started Checklist

- [ ] Clone the repository
- [ ] Run `./install.sh` or `./install_simple.sh`
- [ ] Configure `.env` file with your settings
- [ ] Start the development server with `./run.sh`
- [ ] Visit http://localhost:8000/docs to explore the API
- [ ] Run `./simple-test.sh` to verify everything works
- [ ] Check out the [Setup Guide](SETUP.md) for detailed instructions

**Need help?** Check the troubleshooting section in [SETUP.md](SETUP.md) or review the test files for usage examples.
