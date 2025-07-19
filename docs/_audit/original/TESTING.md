# Testing Guide

This document provides comprehensive information about testing in the OrianeSearch FastAPI project.

## Overview

Our testing strategy includes:
- **Unit Tests**: Test individual components in isolation with mocked dependencies
- **Integration Tests**: Test API endpoints and service interactions
- **Code Quality**: Linting, formatting, and type checking
- **Security**: Static analysis for security vulnerabilities
- **Coverage**: Code coverage reporting

## Quick Start

### 1. Install Dependencies
```bash
# Install all dependencies including test tools
pip install -r requirements.txt
```

### 2. Run All Tests
```bash
# Run comprehensive test suite
./scripts/test.sh --local
```

### 3. Development Commands
```bash
# Format code
./scripts/dev-tools.sh format

# Run linting
./scripts/dev-tools.sh lint

# Run type checking
./scripts/dev-tools.sh typecheck

# Run unit tests only
./scripts/dev-tools.sh test-unit

# Run integration tests only
./scripts/dev-tools.sh test-integration

# Run tests with coverage
./scripts/dev-tools.sh test-coverage
```

## Test Structure

```
tests/
├── __init__.py
├── conftest.py                 # Global pytest configuration
├── fixtures/                   # Test fixtures and utilities
│   ├── __init__.py
│   ├── conftest.py            # Common fixtures
│   └── sdk_fixtures.py        # Extraction SDK fixtures
├── unit/                      # Unit tests
│   ├── __init__.py
│   ├── test_s3_service.py     # S3Service tests with mocked AWS
│   ├── test_qdrant_service.py # QdrantService tests with mocked Qdrant
│   └── test_embeddings_service.py # EmbeddingsService tests
└── integration/               # Integration tests
    ├── __init__.py
    └── test_api_endpoints.py   # FastAPI endpoint tests
```

## Unit Tests

Unit tests focus on testing individual components in isolation:

### S3Service Tests (`tests/unit/test_s3_service.py`)
- Tests all S3 operations with mocked boto3
- Covers upload, download, delete, file existence checks
- Tests error handling and exception scenarios
- Validates signed URL generation

### QdrantService Tests (`tests/unit/test_qdrant_service.py`)
- Tests vector database operations with mocked Qdrant client
- Covers search, upsert, delete, and retrieval operations
- Tests retry logic and error handling
- Validates connection management

### EmbeddingsService Tests (`tests/unit/test_embeddings_service.py`)
- Tests embedding generation with mocked SDK
- Covers async operations and error handling
- Tests health check functionality

## Integration Tests

Integration tests validate the complete API functionality:

### API Endpoint Tests (`tests/integration/test_api_endpoints.py`)
- Tests health and readiness endpoints
- Tests search endpoints (text and image search)
- Tests content upload endpoints (image and video)
- Tests middleware functionality (CORS, security headers)
- Uses FastAPI TestClient for realistic API testing

## Fixtures

### Common Fixtures (`tests/fixtures/conftest.py`)
- Test settings configuration
- Environment variable mocking
- Sample test data (images, videos)
- Temporary directory management

### SDK Fixtures (`tests/fixtures/sdk_fixtures.py`)
- Mock AsyncOrianeExtractionSDK
- Sample embeddings and metadata
- Temporary directories for video/frame processing
- Pre-configured mock responses

## Running Tests

### Local Development
```bash
# Run all tests locally
./scripts/test.sh --local

# Run specific test categories
pytest tests/unit/ -v                    # Unit tests only
pytest tests/integration/ -v             # Integration tests only
pytest -m "not slow" -v                  # Skip slow tests
pytest -k "test_s3" -v                  # Run S3-related tests only
```

### Docker Environment
```bash
# Run tests inside Docker container
./scripts/test.sh --docker
```

### Individual Commands
```bash
# Code quality checks
./scripts/dev-tools.sh format            # Auto-format code
./scripts/dev-tools.sh lint              # Check linting
./scripts/dev-tools.sh typecheck         # Type checking
./scripts/dev-tools.sh security          # Security scan

# Test execution
./scripts/dev-tools.sh test-unit         # Unit tests
./scripts/dev-tools.sh test-integration  # Integration tests
./scripts/dev-tools.sh test-coverage     # Tests with coverage

# Utilities
./scripts/dev-tools.sh install           # Install dependencies
./scripts/dev-tools.sh clean             # Clean temp files
```

## Coverage Reports

Test coverage reports are generated in multiple formats:

### Terminal Output
Shows coverage percentage for each file and highlights missing lines.

### HTML Report
```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html:htmlcov

# Open report in browser
open htmlcov/index.html
```

### XML Report (for CI/CD)
```bash
pytest --cov=app --cov-report=xml
```

## Configuration Files

### pytest.ini
- Test discovery settings
- Coverage configuration
- Async test support
- Warning filters

### mypy.ini
- Type checking configuration
- Import handling for third-party libraries
- Strict typing settings

### pyproject.toml
- Black formatter settings
- isort import sorting
- Coverage reporting
- Bandit security settings

## Continuous Integration

### GitHub Actions (`.github/workflows/ci-cd.yml`)
The CI/CD pipeline includes:

1. **Linting and Formatting**: Black, isort, flake8
2. **Type Checking**: MyPy static analysis
3. **Security Scanning**: Bandit security analysis
4. **Testing**: Unit and integration tests with coverage
5. **Docker Build**: Multi-platform Docker image builds
6. **Vulnerability Scanning**: Container security scanning
7. **Deployment**: Automated staging and production deployments

### Pipeline Stages
```yaml
Jobs:
  ├── lint-and-format     # Code quality checks
  ├── type-check          # Type checking with MyPy
  ├── security-scan       # Security analysis with Bandit
  ├── test               # Unit and integration tests
  ├── build-docker       # Docker image build and push
  ├── vulnerability-scan  # Container vulnerability scanning
  ├── deploy-staging     # Deploy to staging environment
  └── deploy-production  # Deploy to production environment
```

## Environment Variables

Test environment variables are automatically set:

```bash
TESTING=true
DATABASE_URL=sqlite:///./test.db
AWS_ACCESS_KEY_ID=test_key
AWS_SECRET_ACCESS_KEY=test_secret
AWS_REGION=us-east-1
QDRANT_URL=http://localhost:6333
QDRANT_KEY=test-key
SECRET_KEY=test-secret-key
```

## Mocking Strategy

### AWS Services (S3)
- Mock boto3 client completely
- Test all S3 operations without real AWS calls
- Simulate various error conditions and responses

### Qdrant Vector Database
- Mock QdrantClient for all vector operations
- Test search, upsert, delete operations
- Simulate connection errors and retries

### Extraction SDK
- Mock AsyncOrianeExtractionSDK completely
- Provide realistic sample data for embeddings
- Test async initialization and processing

## Best Practices

### Writing Tests
1. **Isolation**: Each test should be independent
2. **Descriptive Names**: Test names should clearly describe what's being tested
3. **Arrange-Act-Assert**: Structure tests with clear setup, execution, and validation
4. **Mock External Dependencies**: Don't make real network calls in tests
5. **Test Edge Cases**: Include error scenarios and boundary conditions

### Test Data
1. **Use Fixtures**: Create reusable test data with pytest fixtures
2. **Realistic Data**: Use realistic sample data that matches production
3. **Temporary Files**: Use temporary directories for file-based tests
4. **Clean Up**: Ensure tests clean up after themselves

### Performance
1. **Fast Tests**: Unit tests should complete in milliseconds
2. **Parallel Execution**: Use pytest-xdist for parallel test execution
3. **Skip Slow Tests**: Mark slow tests and provide options to skip them
4. **Efficient Mocking**: Use lightweight mocks instead of real services

## Troubleshooting

### Common Issues

#### Import Errors
```bash
# Ensure project root is in Python path
export PYTHONPATH="${PYTHONPATH}:${PWD}"
```

#### Missing Dependencies
```bash
# Install all test dependencies
pip install -r requirements.txt
```

#### Permission Errors
```bash
# Make scripts executable
chmod +x scripts/*.sh
```

#### Coverage Issues
```bash
# Clean coverage files
rm -rf .coverage htmlcov/
./scripts/dev-tools.sh clean
```

### Debug Mode
```bash
# Run tests with debugging
pytest -v -s --pdb                    # Drop to debugger on failures
pytest --lf                           # Run last failed tests only
pytest -x                             # Stop on first failure
```

## Contributing

When adding new features:

1. **Write Tests First**: Follow TDD approach when possible
2. **Maintain Coverage**: Ensure new code has adequate test coverage
3. **Update Documentation**: Update this guide when adding new test patterns
4. **Run All Checks**: Use `./scripts/test.sh` before submitting PRs

## Resources

- [pytest Documentation](https://pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
- [Coverage.py](https://coverage.readthedocs.io/)
- [MyPy Documentation](https://mypy.readthedocs.io/)
