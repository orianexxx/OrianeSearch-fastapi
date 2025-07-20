#!/bin/bash

# Cleanup Docker volumes and restart services with temporary storage
# Author: Alex Colls

set -e

echo "🧹 Cleaning up Docker volumes and restarting with temporary storage..."

# Stop all services
echo "📦 Stopping all services..."
docker compose down

# Remove any existing volumes (including old persistent ones)
echo "🗑️ Removing existing volumes..."
docker volume ls | grep "orianesearch-fastapi_" | awk '{print $2}' | xargs -r docker volume rm
echo "✅ Old volumes removed"

# Clean up unused Docker resources
echo "🧽 Cleaning up unused Docker resources..."
docker system prune -f --volumes

# Start services with temporary storage
echo "🚀 Starting services with temporary storage..."
docker compose up -d

echo "✅ All done! Services are now running with temporary storage."
echo "📝 Note: All data will be lost when containers are stopped/removed."
echo ""
echo "📊 Service status:"
docker compose ps
