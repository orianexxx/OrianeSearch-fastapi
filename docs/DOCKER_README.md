# OrianeSearch FastAPI - Containerization Guide

This document provides comprehensive information about the containerized setup for the OrianeSearch FastAPI application.

## Architecture Overview

The application uses a multi-service Docker architecture with the following components:

### Core Services
- **API**: FastAPI application (port 8000/8001)
- **PostgreSQL**: Primary database (port 5432)
- **Redis**: Cache and message broker (port 6379)
- **Qdrant**: Vector database for embeddings (ports 6333, 6334)
- **MinIO**: Object storage (ports 9000, 9001)

### Optional Services
- **Celery Worker**: Background task processing
- **Celery Beat**: Scheduled task management
- **Prometheus**: Metrics collection (port 9090)
- **Adminer**: Database administration UI (port 8080)

## Quick Start

### 1. Development Setup

For local development with Docker:

```bash
# Start development environment
./scripts/dev.sh --docker

# Or with specific options
./scripts/dev.sh --docker --rebuild
```

For local development without Docker:

```bash
# Start with local Python environment
./scripts/dev.sh --local
```

### 2. Testing

Run tests locally:

```bash
./scripts/test.sh --local
```

Run tests in Docker:

```bash
./scripts/test.sh --docker
```

### 3. Production Deployment

Deploy to staging:

```bash
./scripts/deploy.sh --env staging --backup
```

Deploy to production:

```bash
./scripts/deploy.sh --env production --backup --pull
```

## Docker Compose Profiles

The setup uses Docker Compose profiles to organize services:

- **Default**: `api`, `postgres`, `redis`, `qdrant`, `minio`
- **dev**: Development API server with hot reload
- **worker**: Celery worker and beat services
- **tools**: Adminer database UI
- **monitoring**: Prometheus metrics collection

### Profile Usage Examples

```bash
# Start with development API
docker-compose --profile dev up -d

# Start with workers
docker-compose --profile worker up -d

# Start with database tools
docker-compose --profile tools up -d

# Start with monitoring
docker-compose --profile monitoring up -d

# Start multiple profiles
docker-compose --profile dev --profile tools --profile monitoring up -d
```

## Multi-Stage Dockerfile

The Dockerfile uses a multi-stage build approach:

1. **Builder Stage**: Installs build dependencies and creates virtual environment
2. **Production Stage**: Minimal runtime image with only necessary components
3. **Development Stage**: Adds development tools for local development

### Build Targets

```bash
# Build for production
docker build --target production -t oriane-api:prod .

# Build for development
docker build --target development -t oriane-api:dev .
```

## Environment Configuration

### Environment Variables

Key environment variables in `.env` file:

```bash
# Core Configuration
DATABASE_URL=postgresql://postgres:password@postgres:5432/fastapi_db
REDIS_URL=redis://redis:6379/0
QDRANT_URL=http://qdrant:6333
MINIO_ENDPOINT=minio:9000

# Service-specific
QDRANT_COLLECTION_NAME=documents
MINIO_BUCKET_NAME=oriane-documents
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Service URLs

| Service | Development | Production | Notes |
|---------|------------|------------|-------|
| API | http://localhost:8001 | http://localhost:8000 | Dev uses port 8001 |
| API Docs | http://localhost:8001/docs | http://localhost:8000/docs | Swagger UI |
| PostgreSQL | localhost:5432 | localhost:5432 | Direct connection |
| Redis | localhost:6379 | localhost:6379 | Direct connection |
| Qdrant | http://localhost:6333 | http://localhost:6333 | REST API |
| MinIO Console | http://localhost:9001 | http://localhost:9001 | Web UI |
| Adminer | http://localhost:8080 | - | Dev/tools only |
| Prometheus | http://localhost:9090 | http://localhost:9090 | Monitoring |

## Script Usage

### Development Script (`scripts/dev.sh`)

```bash
# Usage
./scripts/dev.sh [OPTIONS]

# Options
-h, --help      Show help message
-d, --docker    Use Docker development mode
-l, --local     Use local development mode (default)
-c, --clean     Clean up containers and volumes
--logs          Show logs for running containers
--rebuild       Rebuild Docker images
```

### Test Script (`scripts/test.sh`)

```bash
# Usage
./scripts/test.sh [OPTIONS]

# Options
-h, --help      Show help message
-d, --docker    Run tests inside Docker container
-l, --local     Run tests locally (default)
```

### Deploy Script (`scripts/deploy.sh`)

```bash
# Usage
./scripts/deploy.sh [OPTIONS]

# Options
-h, --help          Show help message
-e, --env ENV       Environment (staging|production) [default: staging]
-t, --tag TAG       Docker image tag [default: latest]
-d, --down         Stop all services
--backup           Create database backup before deployment
--rollback         Rollback to previous deployment
--health           Check health of deployed services
--logs             Show logs for deployed services
--pull             Pull latest images before deployment
```

## Service Configuration

### Redis Configuration

Redis is configured with:
- Persistence enabled (AOF + RDB)
- Optimized for caching and message queuing
- Configuration file: `config/redis.conf`

### Qdrant Configuration

Qdrant vector database configured with:
- HTTP API on port 6333
- gRPC API on port 6334
- Persistent storage
- Configuration file: `config/qdrant.yaml`

### MinIO Configuration

MinIO object storage configured with:
- API endpoint on port 9000
- Web console on port 9001
- Default credentials: `minioadmin/minioadmin`
- Auto-bucket creation for application

### Prometheus Configuration

Monitoring setup with:
- Application metrics scraping
- Service health monitoring
- Configurable retention policies
- Configuration file: `config/prometheus.yml`

## Data Persistence

All data is persisted using Docker volumes:

- `postgres_data`: PostgreSQL database files
- `redis_data`: Redis persistence files
- `qdrant_data`: Vector database storage
- `minio_data`: Object storage files
- `prometheus_data`: Metrics and monitoring data

## Networking

Services communicate through a custom Docker network (`oriane-network`) with:
- Subnet: 172.20.0.0/16
- Internal DNS resolution
- Isolated from other Docker networks
- Port exposure only where needed

## Health Checks

All services include health checks:

```bash
# Check all service health
./scripts/deploy.sh --health

# Individual service checks
docker-compose ps
```

## Logging

Centralized logging configuration:
- Application logs in `./logs` directory
- Docker container logs via `docker-compose logs`
- Structured JSON logging in production

## Security Considerations

### Development
- Default passwords for local development
- No SSL/TLS encryption
- Open network access for debugging

### Production
- Change all default passwords
- Enable SSL/TLS for external connections
- Restrict network access
- Use secrets management
- Enable authentication on services

## Troubleshooting

### Common Issues

1. **Port conflicts**:
   ```bash
   # Check what's using ports
   netstat -tulpn | grep :8000
   
   # Stop conflicting services
   ./scripts/deploy.sh --down
   ```

2. **Database connection issues**:
   ```bash
   # Check PostgreSQL logs
   docker-compose logs postgres
   
   # Test database connection
   docker-compose exec postgres pg_isready -U postgres
   ```

3. **Memory issues**:
   ```bash
   # Check Docker system usage
   docker system df
   
   # Clean up unused resources
   docker system prune -f
   ```

4. **Service startup failures**:
   ```bash
   # Check individual service logs
   docker-compose logs [service-name]
   
   # Restart specific service
   docker-compose restart [service-name]
   ```

### Log Collection

```bash
# All service logs
./scripts/deploy.sh --logs

# Specific service logs
docker-compose logs -f api
docker-compose logs -f postgres
docker-compose logs -f qdrant
```

## Performance Optimization

### Docker Optimization
- Multi-stage builds reduce image size
- .dockerignore excludes unnecessary files
- Layer caching for faster rebuilds
- Health checks for reliability

### Service Optimization
- Redis configured for optimal caching
- Qdrant optimized for vector operations
- PostgreSQL with production settings
- MinIO with appropriate storage configuration

## Backup and Recovery

### Database Backup

```bash
# Manual backup
./scripts/deploy.sh --backup

# Automated backup in deployment
./scripts/deploy.sh --env production --backup
```

### Restore Process

```bash
# Rollback to previous state
./scripts/deploy.sh --rollback
```

## Development Workflow

1. **Start development environment**:
   ```bash
   ./scripts/dev.sh --docker
   ```

2. **Make code changes** (hot reload enabled in dev mode)

3. **Run tests**:
   ```bash
   ./scripts/test.sh --docker
   ```

4. **Deploy to staging**:
   ```bash
   ./scripts/deploy.sh --env staging
   ```

5. **Deploy to production**:
   ```bash
   ./scripts/deploy.sh --env production --backup
   ```

## Monitoring and Observability

- **Health endpoints**: `/health` on all services
- **Metrics collection**: Prometheus integration
- **Structured logging**: JSON format in production
- **Container monitoring**: Resource usage tracking

For more information, refer to the main project documentation and individual service configurations.
