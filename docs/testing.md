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
Install all dependencies including test tools:
```bash
./scripts/install-deps.sh
```

### 2. Run All Tests
Run comprehensive test suite:
```bash
./scripts/test.sh --local
```

### 3. Development Commands
Format code:
```bash
./scripts/format.sh
```

Run linting:
```bash
./scripts/lint.sh
```

Run type checking:
```bash
./scripts/typecheck.sh
```

Run unit tests only:
```bash
./scripts/test-unit.sh
```

Run integration tests only:
```bash
./scripts/test-integration.sh
```

Run tests with coverage:
```bash
./scripts/test-coverage.sh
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

## Environment Variables

Test environment variables are automatically set in `.env.test`:

```env
TESTING=true
DATABASE_URL=sqlite:///./test.db
AWS_ACCESS_KEY_ID=test_key
AWS_SECRET_ACCESS_KEY=test_secret
AWS_REGION=us-east-1
QDRANT_URL=http://localhost:6333
QDRANT_KEY=test-key
SECRET_KEY=test-secret-key
```

## Running Tests

### Local Development
Run all tests locally:
```bash
./scripts/test.sh --local
```

Run specific test categories:
```bash
./scripts/test-unit.sh          # Unit tests only
./scripts/test-integration.sh   # Integration tests only
./scripts/test-slow.sh          # Skip slow tests
```

### Docker Environment
Run tests inside Docker container:
```bash
./scripts/test.sh --docker
```

## Coverage Reports

Test coverage reports are generated in multiple formats:

### Generate HTML coverage report
```bash
./scripts/test-coverage.sh --html
```

### Generate XML report (for CI/CD)
```bash
./scripts/test-coverage.sh --xml
```

## Continuous Integration

For more details on CI/CD pipeline configuration, see [/docs/operations/deployment_guide.md](/docs/operations/deployment_guide.md).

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

## Troubleshooting

### Common Issues

#### Import Errors
Ensure project root is in Python path:
```bash
./scripts/fix-imports.sh
```

#### Missing Dependencies
Install all test dependencies:
```bash
./scripts/install-deps.sh
```

#### Permission Errors
Make scripts executable:
```bash
./scripts/fix-permissions.sh
```

### Debug Mode
Run tests with debugging:
```bash
./scripts/test-debug.sh          # Drop to debugger on failures
./scripts/test-last-failed.sh    # Run last failed tests only
./scripts/test-stop-first.sh     # Stop on first failure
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
