# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- AWS IAM user and permissions management functionality
- Enhanced oriane-devops-cli with IAM operations
- Automated EKS deployment permissions setup

## [2.0.0] - 2025-07-21

### BREAKING CHANGES
- Complete removal of JWT authentication system
- All API endpoints now require API key authentication
- User authentication and related endpoints removed

### Added
- API key authentication system with `require_api_key` dependency
- Comprehensive CORS configuration with environment-based origins
- Production-ready Docker image with multi-stage build (development target)
- ECR deployment capability with automated image push
- CORS verification scripts for testing cross-origin configurations
- Enhanced Swagger UI documentation with proper controller organization
- New SDK installation script (`scripts/install_sdk.sh`) for automated submodule management
- Simple API test script (`simple-test.sh`) for basic endpoint validation

### Changed
- **BREAKING**: Replaced JWT authentication with API key authentication
- All API endpoints now require API key authentication (except health and metrics)
- Updated environment configuration to support CORS origins from .env file
- Reorganized API route structure with clear controller names and priorities:
  1. 🔍 Semantic Search
  2. 📤 Content Upload  
  3. 🔍 Content Search
  4. 🧠 Embeddings
- Enhanced README.md with updated authentication and deployment instructions
- Simplified health check testing approach in `run-tests.sh`
- Updated extraction_sdk submodule to latest version (2025-07-21)
- Made storage temporary and removed MINIO dependencies
- Removed SQL database dependencies and PostgreSQL from docker-compose.yml
- Updated AWS Account ID in environment configuration (509399609859)

### Removed
- **BREAKING**: Complete JWT authentication system removal
- Removed `app/auth/` directory and all JWT-related modules
- Removed user authentication endpoints and dependencies
- Removed JWT-related test files (`tests/test_auth.py`)
- Removed `scripts/cleanup-volumes.sh` cleanup script
- Removed MINIO storage dependencies
- Removed PostgreSQL database dependencies

### Fixed
- CORS configuration now properly loads from environment variables
- Fixed Docker build process with correct target specification
- Resolved ECR push issues with proper build context and Dockerfile path
- Fixed oriane-devops-cli argument parsing for deployment parameters
- Enhanced API endpoint testing reliability
- Repository cleanup and documentation improvements

### Deployment
- Successfully built and pushed Docker image to ECR: `509399609859.dkr.ecr.us-east-1.amazonaws.com/oriane-search-api-v1:latest`
- Application is ready for EKS deployment (pending IAM permissions)

## Previous Changes

### [2025-07-20] - Repository Modernization
- Added PR template with user rules compliance checklist
- Complete PostgreSQL removal from docker-compose.yml
- Upgraded SDK with fast transformers
- Documentation enhancements
- Repository cleanup and optimization

### [Earlier] - Initial Development
- Core FastAPI application structure
- Docker containerization setup
- API endpoints for image processing and search
- Integration with extraction SDK submodule
- Basic testing infrastructure
