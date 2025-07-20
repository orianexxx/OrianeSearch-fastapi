# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- New SDK installation script (`scripts/install_sdk.sh`) for automated submodule management
- Simple API test script (`simple-test.sh`) for basic endpoint validation
- Enhanced Swagger documentation and cleaned up routes

### Changed
- Simplified health check testing approach in `run-tests.sh`
- Updated extraction_sdk submodule to latest version (2025-07-21)
- Made storage temporary and removed MINIO dependencies
- Removed SQL database dependencies and PostgreSQL from docker-compose.yml

### Removed
- Removed `scripts/cleanup-volumes.sh` cleanup script
- Removed MINIO storage dependencies
- Removed PostgreSQL database dependencies

### Fixed
- Repository cleanup and documentation improvements
- Enhanced API endpoint testing reliability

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
