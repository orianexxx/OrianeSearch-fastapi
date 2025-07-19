# Docker Guide

This guide covers how to run OrianeSearch using Docker and Docker Compose.

## Docker Setup

1. **Install Docker**: Ensure the latest Docker engine is installed.
2. **Setup Docker Compose**: Install `docker-compose` for managing multi-container setups.

## Building the Docker Image

Use a comprehensive Dockerfile to automate builds:

```dockerfile
# Base image
FROM python:3.9-slim AS base

# Install dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev

# Set work directory
WORKDIR /app

# Install python dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Note**: Use multi-stage builds for production optimization.

## Running with Docker

The application can be executed as a single standalone Docker container:

```bash
docker run -p 8000:8000 your-image-name
```

## Docker Compose

Deploy a multi-container setup including Redis, Qdrant, and MinIO:

```yaml
version: '3.8'
services:
  api:
    build:
      context: .
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
    depends_on:
      - redis
      - qdrant
  redis:
    image: redis:7-alpine
  qdrant:
    image: qdrant/qdrant:latest
```

## Environment Variables in Docker

Environment variables can be passed in two ways:
1. **Inline**: Directly in the Docker command.
2. **Using `env_file`**: Reference a `.env` file containing variables.

```yaml
api:
  env_file:
    - .env
```

## Volume Mounting

Ensure code reloading by mapping local source directories to container paths:

```yaml
volumes:
  - .:/app:ro  # Read-only for production
```

## Networking

Docker Compose sets up a default bridge network that containers use for communication.
Customize with named networks if needed:

```yaml
networks:
  custom-network:
    driver: bridge
```

## Multi-stage Builds

Optimize image size and performance by using multi-stage builds:

1. **Development Stage**: Install debugging tools, create editable volumes.
2. **Production Stage**: Minimize size, reduce layers, and exclude dev tools.

## Production Docker Configuration

Use environment production values, persistent storage, and disable debug:

- Use separate production profiles tuned for scalability and resilience.
- Integrate with logging frameworks and monitoring systems.
