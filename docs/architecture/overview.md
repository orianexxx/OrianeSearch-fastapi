# Architecture Overview

This document provides a high-level overview of the OrianeSearch FastAPI application architecture.

## System Architecture

OrianeSearch is built as a modern, production-ready FastAPI application with the following key architectural principles:

- **API-First Design**: RESTful API with versioned endpoints (`/api/v1/`)
- **Microservices-Ready**: Modular service layer with dependency injection
- **Asynchronous Processing**: Background tasks via Celery for heavy operations
- **Vector Search**: Semantic search capabilities using Qdrant vector database
- **Cloud-Native**: S3-compatible object storage and containerized deployment

## Core Components

### Application Layer
- **FastAPI Framework**: Modern Python web framework with automatic OpenAPI documentation
- **Authentication**: JWT and API key-based authentication with rate limiting
- **Security Middleware**: CORS, security headers, and input validation

### Business Logic Layer
- **Services**: Modular services for embeddings, vector search, S3 operations
- **Task Queue**: Celery workers for video processing and batch operations
- **Models**: Pydantic models for request/response validation

### Data Layer
- **Vector Database**: Qdrant for storing and searching embeddings
- **Object Storage**: AWS S3 (or compatible) for file storage
- **Cache**: Redis for session storage and task queue

## Technology Stack

### Backend
- **Runtime**: Python 3.9+
- **Framework**: FastAPI 0.104.1 with Uvicorn ASGI server
- **Authentication**: JWT tokens with python-jose
- **Validation**: Pydantic v2 for data models

### Data Storage
- **Vector Database**: Qdrant for embeddings storage and similarity search
- **Object Storage**: AWS S3 for files (images, videos, extracted frames)
- **Cache/Queue**: Redis for caching and Celery task queue

### AI/ML Components
- **Embeddings**: CLIP model via OrianeExtractionSDK
- **Image Processing**: Pillow for image manipulation
- **Video Processing**: Custom video frame extraction pipeline

### Infrastructure
- **Containerization**: Docker with multi-stage builds
- **Orchestration**: Docker Compose for local development
- **Monitoring**: Prometheus metrics with structured logging
- **Documentation**: MkDocs with Material theme

## Design Principles

1. **Separation of Concerns**: Clear boundaries between API, business logic, and data layers
2. **Dependency Injection**: Services injected as dependencies for testability
3. **Configuration Management**: Environment-based configuration with validation
4. **Error Handling**: Consistent HTTP status codes and error responses
5. **Async-First**: Non-blocking I/O for scalability
6. **Type Safety**: Full type hints with mypy support

## Related Documents

- [Data Flow](data_flow.md)
- [System Topology Diagram](diagrams/system_topology.drawio)
- [API Reference](../api/reference.md)
- [Deployment Guide](../operations/deployment_guide.md)
