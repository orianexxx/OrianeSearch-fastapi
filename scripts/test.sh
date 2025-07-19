#!/bin/bash

# Advanced Test Runner Script with Docker Support

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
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

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo "Options:"
    echo "  -h, --help      Show this help message"
    echo "  -d, --docker    Run tests inside Docker container"
    echo "  -l, --local     Run tests locally using virtual environment (default)"
}

# Default values
USE_DOCKER=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        -d|--docker)
            USE_DOCKER=true
            shift
            ;;
        -l|--local)
            USE_DOCKER=false
            shift
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Function to run tests inside Docker
run_tests_docker() {
    print_status "Running tests inside Docker container..."
    docker-compose exec api-dev pytest tests/ --cov=app --cov-report=term-missing
    print_success "Tests inside Docker completed!"
}

# Function to run tests locally
run_tests_local() {
    print_status "Running comprehensive test suite locally..."

    # Check if Python 3 is available
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed or not in PATH"
        exit 1
    fi

    # Check if virtual environment exists and activate it
    if [ -d "venv" ]; then
        print_status "Activating virtual environment..."
        source venv/bin/activate
    else
        print_warning "Virtual environment not found, running without it."
    fi

    # Install all dependencies including test dependencies
    print_status "Installing dependencies..."
    pip install -U -r requirements.txt 1> /dev/null 2>&1

    # Set test environment variables
    export TESTING=true
    export DATABASE_URL="sqlite:///./test.db"
    export AWS_ACCESS_KEY_ID="test_key"
    export AWS_SECRET_ACCESS_KEY="test_secret"
    export AWS_REGION="us-east-1"
    export QDRANT_URL="http://localhost:6333"
    export QDRANT_KEY="test-key"
    export SECRET_KEY="test-secret-key"

    # Run code formatting check
    print_status "Checking code formatting with black..."
    if command -v black &> /dev/null; then
        black --check --diff app/ tests/ || {
            print_warning "Code formatting issues found. Run 'black app/ tests/' to fix."
        }
    else
        print_warning "Black formatter not found, skipping format check."
    fi

    # Run import sorting check
    print_status "Checking import sorting with isort..."
    if command -v isort &> /dev/null; then
        isort --check-only --diff app/ tests/ || {
            print_warning "Import sorting issues found. Run 'isort app/ tests/' to fix."
        }
    else
        print_warning "isort not found, skipping import check."
    fi

    # Run linting
    print_status "Running flake8 linter..."
    if command -v flake8 &> /dev/null; then
        flake8 app/ tests/ --max-line-length=88 --extend-ignore=E203,W503 || {
            print_warning "Linting issues found."
        }
    else
        print_warning "flake8 not found, skipping linting."
    fi

    # Run type checking
    print_status "Running MyPy type checking..."
    if command -v mypy &> /dev/null; then
        mypy app/ --ignore-missing-imports || {
            print_warning "Type checking issues found."
        }
    else
        print_warning "MyPy not found, skipping type checking."
    fi

    # Run unit tests
    print_status "Running unit tests..."
    pytest tests/unit/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov

    # Run integration tests
    print_status "Running integration tests..."
    pytest tests/integration/ -v --cov=app --cov-append --cov-report=term-missing --cov-report=html:htmlcov

    # Generate coverage report
    print_status "Generating coverage report..."
    if command -v coverage &> /dev/null; then
        coverage report --show-missing
        coverage xml  # For CI/CD systems
    fi

    print_success "Comprehensive test suite completed!"
    print_status "Coverage report available at: htmlcov/index.html"
}

# Main execution
main() {
    print_status "🧪 FastAPI Test Runner"

    # Prepare environment
    if [ "$USE_DOCKER" = true ]; then
        # Run tests inside Docker
        run_tests_docker
    else
        # Run tests locally
        run_tests_local
    fi
}

# Run main function
main
