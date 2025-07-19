#!/bin/bash

# Docker development environment script

set -e

echo "🐳 Setting up Docker development environment..."

# Copy .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️ Creating .env file from example..."
    cp .env.example .env
    echo "✅ Please update .env with your configuration"
fi

# Build and start services
echo "🔨 Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

# Show service status
echo "📊 Service status:"
docker-compose ps

echo ""
echo "🎉 Development environment is ready!"
echo "📱 Application: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "🗄️ Database Admin: http://localhost:8080"
echo ""
echo "🔧 Useful commands:"
echo "  docker-compose logs -f app    # View application logs"
echo "  docker-compose exec app bash  # Access application container"
echo "  docker-compose down           # Stop all services"
