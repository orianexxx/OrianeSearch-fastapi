#!/bin/bash

# Run or Build Docker Containers
# Author: Alex Colls

set -e

echo "🐳 Docker Container Manager"
echo "==========================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# Function to show usage
show_usage() {
    echo -e "${BLUE}Usage:${NC}"
    echo "  $0                  # Start services (build if needed)"
    echo "  $0 build            # Force rebuild containers"
    echo "  $0 dev              # Start development services"
    echo "  $0 stop             # Stop all services"
    echo "  $0 logs             # Show logs"
    echo "  $0 status           # Show container status"
    echo "  $0 clean            # Clean up containers and volumes"
}

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
        exit 1
    fi
}

# Function to build containers
build_containers() {
    echo -e "${YELLOW}🔨 Building Docker containers...${NC}"
    docker compose build --no-cache
}

# Function to start services
start_services() {
    echo -e "${BLUE}🚀 Starting Docker services...${NC}"
    
    # Check if images exist, build if they don't
    if ! docker images | grep -q "orianesearch-fastapi-api"; then
        echo -e "${YELLOW}📦 Images not found, building...${NC}"
        build_containers
    fi
    
    docker compose up -d
    
    echo -e "${GREEN}✅ Services started successfully!${NC}"
    echo -e "${BLUE}📍 API available at: http://localhost:8000${NC}"
    echo -e "${BLUE}📚 API docs at: http://localhost:8000/docs${NC}"
    echo -e "${BLUE}🔍 Qdrant at: http://localhost:6335${NC}"
}

# Function to start development services
start_dev() {
    echo -e "${BLUE}🔧 Starting development services...${NC}"
    docker compose --profile dev up -d
    
    echo -e "${GREEN}✅ Development services started!${NC}"
    echo -e "${BLUE}📍 Dev API available at: http://localhost:8001${NC}"
    echo -e "${BLUE}📍 Prod API available at: http://localhost:8000${NC}"
}

# Function to stop services
stop_services() {
    echo -e "${YELLOW}🛑 Stopping Docker services...${NC}"
    docker compose down
    echo -e "${GREEN}✅ Services stopped${NC}"
}

# Function to show logs
show_logs() {
    echo -e "${BLUE}📋 Container logs:${NC}"
    docker compose logs --tail=100 -f
}

# Function to show status
show_status() {
    echo -e "${BLUE}📊 Container status:${NC}"
    docker compose ps
    echo ""
    echo -e "${BLUE}💾 Volume usage:${NC}"
    docker system df
}

# Function to clean up
clean_up() {
    echo -e "${YELLOW}🧹 Cleaning up Docker resources...${NC}"
    
    # Stop services
    docker compose down
    
    # Remove containers
    echo -e "${BLUE}🗑️  Removing containers...${NC}"
    docker compose rm -f
    
    # Remove unused volumes
    echo -e "${BLUE}🗑️  Removing unused volumes...${NC}"
    docker volume prune -f
    
    # Remove unused networks
    echo -e "${BLUE}🗑️  Removing unused networks...${NC}"
    docker network prune -f
    
    echo -e "${GREEN}✅ Cleanup completed${NC}"
}

# Main logic
check_docker

case "${1:-start}" in
    "build")
        build_containers
        ;;
    "dev")
        start_dev
        ;;
    "stop")
        stop_services
        ;;
    "logs")
        show_logs
        ;;
    "status")
        show_status
        ;;
    "clean")
        clean_up
        ;;
    "help"|"-h"|"--help")
        show_usage
        ;;
    "start"|"")
        start_services
        ;;
    *)
        echo -e "${RED}❌ Unknown command: $1${NC}"
        show_usage
        exit 1
        ;;
esac
