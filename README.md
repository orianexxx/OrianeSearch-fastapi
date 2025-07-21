# OrianeSearch FastAPI

**Author: Alex Colls**

A production-ready FastAPI application providing AI-powered search capabilities through vector embeddings, image/video processing, and multimodal content search functionality.

---

## Documentation

For comprehensive documentation, see the [project docs](/docs/index.md).

### Key Guides
- [Testing Guide](/docs/testing.md)
- [Authentication & Security](/docs/authentication.md)
- [Containerization Guide](/docs/containerization_guide.md)

## 🏗️ Project Structure

For detailed project structure, see the [Architecture Overview](/docs/architecture/overview.md).

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Docker and Docker Compose (optional)
- Redis (for Celery tasks)
- Qdrant vector database
- AWS S3 access (or compatible object storage)

### Local Development

To set up the development environment, follow these steps. All commands are executed via scripts for reproducibility. Environment variables are configured using `.env` files.

1. **Clone and setup**
   ```bash
   ./scripts/setup.sh
   ```

2. **Environment configuration**
   Copy and configure the environment file:
   ```bash
   ./scripts/setup-env.sh
   ```

3. **Start development server**
   ```bash
   ./scripts/dev.sh
   ```

4. **Access the application**
   - API: http://localhost:8000
   - Interactive API docs (Swagger): http://localhost:8000/docs
   - Health check: http://localhost:8000/health

### Docker Development

1. **Start with Docker**
   ```bash
   ./scripts/docker-dev.sh
   ```

2. **Access services**
   - API: http://localhost:8000
   - Interactive API docs: http://localhost:8000/docs

## 🔧 Environment Setup

The application uses environment variables for configuration. Copy `.env.example` to `.env` and customize using the script:

```bash
./scripts/setup-env.sh
```

### Configuration in .env file

```env
# Core Configuration
PROJECT_NAME="OrianeSearch API"
DEBUG=true
HOST=0.0.0.0
PORT=8000
SECRET_KEY=your-secret-key

# Database Configuration
DATABASE_URL=postgresql://user:pass@host:5432/db
REDIS_URL=redis://localhost:6379/0

# Vector Database (Qdrant)
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=your-api-key

# AWS S3 Configuration
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG...
AWS_REGION=us-east-1
S3_BUCKET_NAME=oriane-content

# Celery Background Tasks
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## 🛠️ Development Tools

### Code Formatting
```bash
./scripts/format.sh
```
Runs `isort`, `black`, and `flake8` for code formatting and linting.

### Testing
```bash
./scripts/test.sh
```
Runs the test suite with pytest.

### Docker Commands
```bash
./scripts/docker-start.sh     # Start all services
./scripts/docker-logs.sh      # View logs
./scripts/docker-shell.sh     # Access app container
./scripts/docker-stop.sh      # Stop all services
```

## 📊 API Documentation

### Swagger/OpenAPI Access

The API provides interactive documentation through Swagger UI and ReDoc:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json

### API Endpoints Overview

#### Health & Monitoring
- `GET /health` - Basic health check
- `GET /ready` - Readiness probe for Kubernetes
- `GET /api/v1/health/detailed` - Detailed health information
- `GET /api/v1/metrics` - Prometheus metrics

#### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - User logout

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

### API Usage Examples

#### 1. Upload an Image

```bash
curl -X POST "http://localhost:8000/api/v1/add/image/user123" \
  -H "Content-Type: multipart/form-data" \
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
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/query_image.jpg"
```

**Response:**
```json
[
  {
    "id": "frame_001",
    "score": 0.95,
    "content_type": "image",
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
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/video.mp4"
```

**Response:**
```json
{
  "message": "Video uploaded and processed successfully. Extracted 150 frames, uploaded 150 to S3, stored 150 embeddings in Qdrant.",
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

#### 5. Get Vector Embeddings

```bash
curl -X POST "http://localhost:8000/api/v1/embeddings/" \
  -H "Content-Type: application/json" \
  -d '{
    "collection_name": "user_images",
    "embedding_id": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

**Response:**
```json
{
  "embedding_id": "550e8400-e29b-41d4-a716-446655440000",
  "collection_name": "user_images",
  "vector": [0.123, -0.456, 0.789, ...],
  "payload": {
    "user_id": "user123",
    "filename": "image.jpg",
    "created_at": "2024-01-15T10:30:00Z"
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
  "details": {
    "field": "file",
    "issue": "File must be an image"
  }
}
```

### Rate Limiting

API endpoints are rate-limited:
- Default: 100 requests per minute per IP
- Configurable via `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS`

### Authentication

Protected endpoints require JWT token in the Authorization header:

```bash
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  "http://localhost:8000/api/v1/protected-endpoint"
```

## 🗄️ Database & Storage

### Relational Database
The application supports both SQLite (development) and PostgreSQL (production):

**SQLite (Default):** Automatically configured for local development.

**PostgreSQL (Production):** Configure in `.env`:
```env
DATABASE_URL=postgresql://username:password@host:port/database
```

### Vector Database (Qdrant)
Used for storing and searching vector embeddings:

- **Collections**: `user_images`, `user_videos`, `watched_frames`
- **Vector Size**: Configurable (default: 384 for MiniLM)
- **Distance Metric**: Cosine similarity

### Object Storage (AWS S3)
Stores uploaded images, videos, and extracted frames:

- **Structure**: `users/{user_id}/img/` and `users/{user_id}/vid/`
- **Formats**: PNG for images, MP4 for videos
- **Access**: Pre-signed URLs for secure access

### Background Task Queue (Celery + Redis)
Handles asynchronous processing:

- **Video processing**: Frame extraction and embedding generation
- **Batch operations**: Bulk image processing
- **Cleanup tasks**: Temporary file management

## 📦 Dependencies

Core dependencies:
- **FastAPI**: Modern, fast web framework
- **Uvicorn**: ASGI server
- **Pydantic**: Data validation using Python type annotations
- **SQLAlchemy**: SQL toolkit and ORM
- **Alembic**: Database migrations

Development dependencies:
- **pytest**: Testing framework
- **black**: Code formatter
- **isort**: Import sorter
- **flake8**: Code linter

## 🔐 Security Features

- Environment-based configuration
- CORS middleware configuration
- JWT token support (ready to implement)
- Input validation with Pydantic
- SQL injection protection with SQLAlchemy

## 📈 Production Deployment

### Docker Production Build
```bash
docker build -t fastapi-app .
docker run -p 8000:8000 fastapi-app
```

### Environment Variables
Set the following for production in your `.env` file:
```env
DEBUG=false
SECRET_KEY=your-secure-secret-key
DATABASE_URL=your-production-database-url
```

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

### Development Workflow

1. **Fork the repository**
   ```bash
   git fork <repository-url>
   git clone <your-fork-url>
   cd <project-directory>
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Set up development environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # Configure your .env file
   ```

4. **Make your changes**
   - Follow PEP 8 style guidelines
   - Add docstrings to new functions and classes
   - Include type hints where appropriate
   - Write tests for new functionality

5. **Run quality checks**
   ```bash
   ./scripts/format.sh    # Format code with black and isort
   ./scripts/test.sh      # Run test suite
   ```

6. **Commit and push**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   git push origin feature/your-feature-name
   ```

7. **Submit a pull request**
   - Provide clear description of changes
   - Include any breaking changes
   - Reference related issues

### Code Style Guidelines

- **Python**: Follow PEP 8, use type hints
- **Docstrings**: Google-style docstrings for all public functions
- **Imports**: Use absolute imports, organize with isort
- **Error Handling**: Use specific exception types
- **Logging**: Use structured logging with appropriate levels

### Testing

- Write unit tests for new services and utilities
- Add integration tests for API endpoints
- Maintain test coverage above 80%
- Use pytest fixtures for test setup

### Documentation

- Update README.md for new features
- Add docstrings to all public functions
- Update API examples if endpoints change
- Include configuration variables in environment section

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
