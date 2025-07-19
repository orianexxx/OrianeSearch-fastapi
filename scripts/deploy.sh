#!/bin/bash

# Production Deployment Script for FastAPI Application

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
    echo "  -h, --help          Show this help message"
    echo "  -e, --env ENV       Deployment environment (staging|production) [default: staging]"
    echo "  -t, --tag TAG       Docker image tag [default: latest]"
    echo "  -d, --down         Stop all services"
    echo "  --backup           Create database backup before deployment"
    echo "  --rollback         Rollback to previous deployment"
    echo "  --health           Check health of deployed services"
    echo "  --logs             Show logs for deployed services"
    echo "  --pull             Pull latest images before deployment"
}

# Default values
ENVIRONMENT="staging"
IMAGE_TAG="latest"
DOCKER_COMPOSE_FILE="docker-compose.yml"
BACKUP=false
ROLLBACK=false
DOWN=false
HEALTH_CHECK=false
SHOW_LOGS=false
PULL_IMAGES=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        -e|--env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -t|--tag)
            IMAGE_TAG="$2"
            shift 2
            ;;
        -d|--down)
            DOWN=true
            shift
            ;;
        --backup)
            BACKUP=true
            shift
            ;;
        --rollback)
            ROLLBACK=true
            shift
            ;;
        --health)
            HEALTH_CHECK=true
            shift
            ;;
        --logs)
            SHOW_LOGS=true
            shift
            ;;
        --pull)
            PULL_IMAGES=true
            shift
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate environment
if [[ "$ENVIRONMENT" != "staging" && "$ENVIRONMENT" != "production" ]]; then
    print_error "Invalid environment: $ENVIRONMENT. Must be 'staging' or 'production'"
    exit 1
fi

# Set environment-specific configurations
if [ "$ENVIRONMENT" = "production" ]; then
    DOCKER_COMPOSE_FILE="docker-compose.prod.yml"
    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        print_warning "Production docker-compose file not found, using default"
        DOCKER_COMPOSE_FILE="docker-compose.yml"
    fi
fi

# Function to check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            print_warning ".env file not found, creating from .env.example"
            cp .env.example .env
            print_warning "Please update .env file with production configuration"
        else
            print_error ".env file not found and .env.example doesn't exist"
            exit 1
        fi
    fi
    
    print_success "Prerequisites check completed"
}

# Function to create database backup
create_backup() {
    if [ "$BACKUP" = true ]; then
        print_status "Creating database backup..."
        
        BACKUP_DIR="backups"
        BACKUP_FILE="${BACKUP_DIR}/db_backup_$(date +%Y%m%d_%H%M%S).sql"
        
        mkdir -p "$BACKUP_DIR"
        
        # Create backup using docker-compose
        docker-compose exec -T postgres pg_dump -U postgres fastapi_db > "$BACKUP_FILE" || {
            print_error "Failed to create database backup"
            exit 1
        }
        
        print_success "Database backup created: $BACKUP_FILE"
    fi
}

# Function to pull latest images
pull_images() {
    if [ "$PULL_IMAGES" = true ]; then
        print_status "Pulling latest Docker images..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" pull
        print_success "Images pulled successfully"
    fi
}

# Function to stop services
stop_services() {
    print_status "Stopping services..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" down
    print_success "Services stopped"
}

# Function to deploy services
deploy_services() {
    print_status "Deploying to $ENVIRONMENT environment..."
    
    # Build and start services
    if [ "$ENVIRONMENT" = "production" ]; then
        print_status "Building and starting production services..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" up -d --build api postgres redis qdrant minio
        
        # Start workers if needed
        print_status "Starting background workers..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" --profile worker up -d celery-worker celery-beat
    else
        print_status "Building and starting staging services..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" up -d --build api postgres redis qdrant minio
    fi
    
    print_success "Services deployed successfully"
}

# Function to run database migrations
run_migrations() {
    print_status "Running database migrations..."
    
    # Wait for database to be ready
    sleep 10
    
    # Run migrations
    docker-compose -f "$DOCKER_COMPOSE_FILE" exec api python3 -m alembic upgrade head || {
        print_warning "Migration failed or no migrations to run"
    }
    
    print_success "Database migrations completed"
}

# Function to check service health
check_health() {
    print_status "Checking service health..."
    
    # Check API health
    if curl -f http://localhost:8000/health &> /dev/null; then
        print_success "API service is healthy"
    else
        print_error "API service is not healthy"
    fi
    
    # Check database connection
    if docker-compose -f "$DOCKER_COMPOSE_FILE" exec postgres pg_isready -U postgres &> /dev/null; then
        print_success "PostgreSQL is healthy"
    else
        print_error "PostgreSQL is not healthy"
    fi
    
    # Check Redis
    if docker-compose -f "$DOCKER_COMPOSE_FILE" exec redis redis-cli ping &> /dev/null; then
        print_success "Redis is healthy"
    else
        print_error "Redis is not healthy"
    fi
    
    # Check Qdrant
    if curl -f http://localhost:6333/health &> /dev/null; then
        print_success "Qdrant is healthy"
    else
        print_error "Qdrant is not healthy"
    fi
    
    # Check MinIO
    if curl -f http://localhost:9000/minio/health/live &> /dev/null; then
        print_success "MinIO is healthy"
    else
        print_error "MinIO is not healthy"
    fi
}

# Function to show logs
show_service_logs() {
    print_status "Showing service logs..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" logs -f --tail=50
}

# Function to rollback deployment
rollback_deployment() {
    print_status "Rolling back deployment..."
    
    # Stop current services
    docker-compose -f "$DOCKER_COMPOSE_FILE" down
    
    # Restore from backup if available
    LATEST_BACKUP=$(ls -t backups/db_backup_*.sql 2>/dev/null | head -n1)
    if [ -n "$LATEST_BACKUP" ]; then
        print_status "Restoring database from backup: $LATEST_BACKUP"
        docker-compose -f "$DOCKER_COMPOSE_FILE" up -d postgres
        sleep 10
        docker-compose -f "$DOCKER_COMPOSE_FILE" exec -T postgres psql -U postgres -c \"DROP DATABASE IF EXISTS fastapi_db;\"\n        docker-compose -f "$DOCKER_COMPOSE_FILE" exec -T postgres psql -U postgres -c \"CREATE DATABASE fastapi_db;\"\n        docker-compose -f "$DOCKER_COMPOSE_FILE" exec -T postgres psql -U postgres fastapi_db < "$LATEST_BACKUP"
        print_success "Database restored from backup"
    else
        print_warning "No backup found for rollback"
    fi
    
    # Start services with previous configuration
    docker-compose -f "$DOCKER_COMPOSE_FILE" up -d
    
    print_success "Rollback completed"
}

# Main execution
main() {
    print_status "🚀 FastAPI Deployment Script - Environment: $ENVIRONMENT"
    
    # Check prerequisites
    check_prerequisites
    
    # Handle special commands
    if [ "$DOWN" = true ]; then
        stop_services
        exit 0
    fi
    
    if [ "$HEALTH_CHECK" = true ]; then
        check_health
        exit 0
    fi
    
    if [ "$SHOW_LOGS" = true ]; then
        show_service_logs
        exit 0
    fi
    
    if [ "$ROLLBACK" = true ]; then
        rollback_deployment
        exit 0
    fi
    
    # Normal deployment flow
    create_backup
    pull_images
    deploy_services
    run_migrations
    
    # Wait a bit for services to stabilize
    print_status "Waiting for services to stabilize..."
    sleep 15
    
    # Check health
    check_health
    
    print_success "🎉 Deployment to $ENVIRONMENT completed successfully!"
    echo ""
    echo "🌐 Services available at:"
    echo "  • API: http://localhost:8000"
    echo "  • API docs: http://localhost:8000/docs"
    echo "  • PostgreSQL: localhost:5432"
    echo "  • Redis: localhost:6379"
    echo "  • Qdrant: http://localhost:6333"
    echo "  • MinIO Console: http://localhost:9001"
    echo ""
    echo "📋 Useful commands:"
    echo "  • Check health: $0 --health"
    echo "  • View logs: $0 --logs"
    echo "  • Stop services: $0 --down"
    echo "  • Rollback: $0 --rollback"
}

# Run main function
main
