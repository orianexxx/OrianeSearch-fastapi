#!/bin/bash

# Development environment startup script
# Supports both local and Docker development modes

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
    echo "  -d, --docker    Use Docker development mode"
    echo "  -l, --local     Use local development mode (default)"
    echo "  -c, --clean     Clean up containers and volumes"
    echo "  --logs         Show logs for running containers"
    echo "  --rebuild      Rebuild Docker images"
}

# Default values
USE_DOCKER=false
CLEAN=false
SHOW_LOGS=false
REBUILD=false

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
        -c|--clean)
            CLEAN=true
            shift
            ;;
        --logs)
            SHOW_LOGS=true
            shift
            ;;
        --rebuild)
            REBUILD=true
            shift
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Function to setup environment
setup_env() {
    # Copy .env file if it doesn't exist
    if [ ! -f ".env" ]; then
        print_status "Creating .env file from example..."
        cp .env.example .env
        print_warning "Please update .env with your configuration"
    fi
    
    # Create necessary directories
    mkdir -p logs config
}

# Function for Docker cleanup
clean_docker() {
    print_status "Cleaning up Docker containers and volumes..."
    docker-compose down -v --remove-orphans || true
    docker system prune -f
    print_success "Docker cleanup completed"
}

# Function to show Docker logs
show_docker_logs() {
    print_status "Showing Docker container logs..."
    docker-compose logs -f --tail=50
}

# Function for Docker development
start_docker_dev() {
    print_status "Starting FastAPI development environment with Docker..."
    
    # Check if Docker is available
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    # Build/rebuild if requested
    if [ "$REBUILD" = true ]; then
        print_status "Rebuilding Docker images..."
        docker-compose build --no-cache
    fi
    
    # Start services
    print_status "Starting core services (postgres, redis, qdrant, minio)..."
    docker-compose up -d postgres redis qdrant minio
    
    print_status "Waiting for services to be ready..."
    sleep 10
    
    print_status "Starting development API server..."
    docker-compose --profile dev up -d api-dev
    
    print_success "Development environment is running!"
    echo ""
    echo "🌐 Services available at:"
    echo "  • API (dev): http://localhost:8001"
    echo "  • API docs: http://localhost:8001/docs"
    echo "  • PostgreSQL: localhost:5432"
    echo "  • Redis: localhost:6379"
    echo "  • Qdrant: http://localhost:6333"
    echo "  • MinIO Console: http://localhost:9001 (minioadmin/minioadmin)"
    echo "  • Adminer: http://localhost:8080 (use --profile tools)"
    echo ""
    echo "📋 Useful commands:"
    echo "  • View logs: $0 --logs"
    echo "  • Stop services: docker-compose down"
    echo "  • Clean up: $0 --clean"
}

# Function for local development
start_local_dev() {
    print_status "Starting FastAPI development server locally..."
    
    # Check if Python 3 is available
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed or not in PATH"
        exit 1
    fi
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        print_status "Creating virtual environment..."
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    print_status "Activating virtual environment..."
    source venv/bin/activate
    
    # Install dependencies
    print_status "Installing dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    
    # Install extraction SDK dependencies if they exist
    if [ -f "extraction_sdk/requirements.txt" ]; then
        print_status "Installing extraction SDK dependencies..."
        pip install -r extraction_sdk/requirements.txt
        print_status "Installing extraction SDK in editable mode..."
        pip install -e extraction_sdk/
    fi
    
    # Start supporting services with Docker (recommended)
    print_status "Starting supporting services with Docker..."
    if command -v docker-compose &> /dev/null; then
        docker-compose up -d postgres redis qdrant minio
        sleep 5
    else
        print_warning "Docker Compose not available. Please start services manually."
    fi
    
    # Start the development server
    print_success "Starting API server on http://localhost:8000"
    print_status "API documentation available at http://localhost:8000/docs"
    python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}

# Main execution
main() {
    print_status "🚀 FastAPI Development Environment Setup"
    
    # Setup environment
    setup_env
    
    # Handle special commands
    if [ "$CLEAN" = true ]; then
        clean_docker
        exit 0
    fi
    
    if [ "$SHOW_LOGS" = true ]; then
        show_docker_logs
        exit 0
    fi
    
    # Start development environment
    if [ "$USE_DOCKER" = true ]; then
        start_docker_dev
    else
        start_local_dev
    fi
}

# Run main function
main
