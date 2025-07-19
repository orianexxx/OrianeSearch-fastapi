# Deployment Guide

This guide covers how to deploy the OrianeSearch FastAPI application in various environments.

## Prerequisites

- **Python 3.9+**: Core runtime
- **Docker**: For containerization
- **AWS Account**: For S3 and other AWS resources
- **Redis**: Cache and message broker
- **Qdrant**: Vector database

## Environment Configuration

### Core Environment

Configuration can be achieved using environment variables specified in a `.env` file:

```env
# General
PROJECT_NAME="OrianeSearch API"
SECRET_KEY="your-secure-key"
DEBUG=false

# AWS S3
AWS_ACCESS_KEY_ID="AWS-ACCESS-KEY"
AWS_SECRET_ACCESS_KEY="AWS-SECRET-KEY"
S3_BUCKET_NAME="oriane-documents"

# Redis
REDIS_URL="redis://localhost:6379/0"

# Qdrant
QDRANT_URL="http://localhost:6333"

```

**Note**: Always ensure secrets like API keys and tokens are secured and not exposed in public repositories.

## Production Deployment

### Cloud Deployment

#### Docker-based
1. **Build and Push Docker Image**:

```bash
docker build -t your-docker-repo/fastapi-app .
docker push your-docker-repo/fastapi-app
```

2. **Deploy on ECS or EKS**:

Leverage AWS ECS or EKS for managed container orchestration. Make sure to set the environment variables and link services like Redis and Qdrant.

3. **Integrate with CloudWatch**:

Monitor logs and metrics using AWS CloudWatch. Ensure proper IAM roles are in place.

### On-Premises Deployment

- **Direct Deployment**: Use Docker Compose.
- **Configuration Consistency**: Ensure `.env` reflects the production values.

```bash
docker-compose -f docker-compose.yml up -d
```

## Staging Deployment

- **Clone Production Setup**: Create a similar environment with slight alterations.
- **Testing**: Run thorough automated tests before production promotion.

## Development Deployment

- **Local Setup**: Use Docker Compose in `dev` mode for local testing.
- **Editable Volumes**: Ensure code reloading by mapping source to Docker volumes.

```bash
docker-compose --profile dev up
```

## Environment Variables

Environment variables are central to configuration and can be adjusted per environment.

## Security Considerations

1. **Secrets Management**
   - Use AWS Secrets Manager or HashiCorp Vault to store sensitive variables.

2. **IAM Roles**
   - Limit permissions to only what is necessary.

3. **SSL/TLS**
   - Always ensure SSL/TLS termination for secure connections.

## Post-Deployment Verification

1. **Health Check**
   - Verify all endpoints are operational: `/health`, `/api/v1/health/detailed`

2. **Security Testing**
   - Run automated security tests against public-facing endpoints.

3. **Load Testing**
   - Simulate traffic to ensure the application can handle load efficiently.

**Conclusion**: Follow this guide to implement a robust deployment pipeline ensuring best practices for security and maintainability.
