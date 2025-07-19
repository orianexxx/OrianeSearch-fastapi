#!/bin/bash

# Development Tools Script - Quick commands for development workflow

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_usage() {
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Available commands:"
    echo "  format           Format code with black and isort"
    echo "  lint             Run linting with flake8"
    echo "  typecheck        Run type checking with mypy"
    echo "  test-unit        Run unit tests only"
    echo "  test-integration Run integration tests only"
    echo "  test-coverage    Run all tests with coverage report"
    echo "  security         Run security scan with bandit"
    echo "  install          Install all dependencies"
    echo "  clean            Clean temporary files and caches"
    echo ""
}

# Format code
format_code() {
    print_status "Formatting code with black and isort..."
    
    if command -v black &> /dev/null; then
        black app/ tests/
        print_success "Code formatted with black"
    else
        print_error "Black not found. Install with: pip install black"
        exit 1
    fi
    
    if command -v isort &> /dev/null; then
        isort app/ tests/
        print_success "Imports sorted with isort"
    else
        print_error "isort not found. Install with: pip install isort"
        exit 1
    fi
}

# Run linting
run_lint() {
    print_status "Running flake8 linting..."
    
    if command -v flake8 &> /dev/null; then
        flake8 app/ tests/ --max-line-length=88 --extend-ignore=E203,W503
        print_success "Linting completed"
    else
        print_error "flake8 not found. Install with: pip install flake8"
        exit 1
    fi
}

# Run type checking
run_typecheck() {
    print_status "Running MyPy type checking..."
    
    if command -v mypy &> /dev/null; then
        mypy app/ --ignore-missing-imports
        print_success "Type checking completed"
    else
        print_error "MyPy not found. Install with: pip install mypy"
        exit 1
    fi
}

# Run unit tests
run_unit_tests() {
    print_status "Running unit tests..."
    
    export TESTING=true
    export DATABASE_URL="sqlite:///./test.db"
    export AWS_ACCESS_KEY_ID="test_key"
    export AWS_SECRET_ACCESS_KEY="test_secret"
    export AWS_REGION="us-east-1"
    export QDRANT_URL="http://localhost:6333"
    export QDRANT_KEY="test-key"
    export SECRET_KEY="test-secret-key"
    
    pytest tests/unit/ -v
    print_success "Unit tests completed"
}

# Run integration tests
run_integration_tests() {
    print_status "Running integration tests..."
    
    export TESTING=true
    export DATABASE_URL="sqlite:///./test.db"
    export AWS_ACCESS_KEY_ID="test_key"
    export AWS_SECRET_ACCESS_KEY="test_secret"
    export AWS_REGION="us-east-1"
    export QDRANT_URL="http://localhost:6333"
    export QDRANT_KEY="test-key"
    export SECRET_KEY="test-secret-key"
    
    pytest tests/integration/ -v
    print_success "Integration tests completed"
}

# Run tests with coverage
run_tests_with_coverage() {
    print_status "Running all tests with coverage..."
    
    export TESTING=true
    export DATABASE_URL="sqlite:///./test.db"
    export AWS_ACCESS_KEY_ID="test_key"
    export AWS_SECRET_ACCESS_KEY="test_secret"
    export AWS_REGION="us-east-1"
    export QDRANT_URL="http://localhost:6333"
    export QDRANT_KEY="test-key"
    export SECRET_KEY="test-secret-key"
    
    pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov
    print_success "Tests with coverage completed"
    print_status "Coverage report available at: htmlcov/index.html"
}

# Run security scan
run_security_scan() {
    print_status "Running security scan with bandit..."
    
    if command -v bandit &> /dev/null; then
        bandit -r app/ --severity-level medium
        print_success "Security scan completed"
    else
        print_error "Bandit not found. Install with: pip install bandit[toml]"
        exit 1
    fi
}

# Install dependencies
install_deps() {
    print_status "Installing all dependencies..."
    
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed or not in PATH"
        exit 1
    fi
    
    python3 -m pip install --upgrade pip
    pip install -r requirements.txt
    
    print_success "Dependencies installed successfully"
}

# Clean temporary files
clean_temp() {
    print_status "Cleaning temporary files and caches..."
    
    # Remove Python cache files
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    find . -type f -name "*.pyo" -delete 2>/dev/null || true
    
    # Remove test artifacts
    rm -rf .pytest_cache/ 2>/dev/null || true
    rm -rf htmlcov/ 2>/dev/null || true
    rm -rf .coverage 2>/dev/null || true
    rm -rf coverage.xml 2>/dev/null || true
    
    # Remove MyPy cache
    rm -rf .mypy_cache/ 2>/dev/null || true
    
    # Remove test databases
    rm -rf test.db 2>/dev/null || true
    rm -rf *.db 2>/dev/null || true
    
    print_success "Temporary files cleaned"
}

# Main execution
if [[ $# -eq 0 ]]; then
    show_usage
    exit 1
fi

case "$1" in
    format)
        format_code
        ;;
    lint)
        run_lint
        ;;
    typecheck)
        run_typecheck
        ;;
    test-unit)
        run_unit_tests
        ;;
    test-integration)
        run_integration_tests
        ;;
    test-coverage)
        run_tests_with_coverage
        ;;
    security)
        run_security_scan
        ;;
    install)
        install_deps
        ;;
    clean)
        clean_temp
        ;;
    *)
        print_error "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac
