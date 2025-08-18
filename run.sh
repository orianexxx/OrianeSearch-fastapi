#!/bin/bash

# Run FastAPI Server Locally
# Author: Alex Colls

set -e

echo "🚀 Starting Oriane Search API Server"
echo "===================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Ensure Poetry is installed
if ! command -v poetry >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Poetry is not installed. Please install Poetry first: https://python-poetry.org/docs/#installation${NC}"
    exit 1
fi

# Use in-project virtualenv and install dependencies via Poetry
echo -e "${BLUE}📦 Ensuring in-project virtualenv and dependencies via Poetry...${NC}"
poetry install --no-interaction

# Show virtualenv path (informational)
VENV_PATH=$(poetry env info --path 2>/dev/null || true)
if [ -n "$VENV_PATH" ]; then
    echo -e "${BLUE}🔧 Using virtualenv: $VENV_PATH${NC}"
fi

# Set environment variables
export PYTHONPATH="${PWD}/src:${PYTHONPATH}"

# Start the server
echo -e "${GREEN}🌟 Starting FastAPI server...${NC}"
echo -e "${BLUE}📍 Server will be available at: http://localhost:8000${NC}"
echo -e "${BLUE}📚 API docs will be available at: http://localhost:8000/docs${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop the server${NC}"
echo ""

# Run with uvicorn via Poetry (uses in-project .venv)
poetry run uvicorn new_api.main:app --host 0.0.0.0 --port 8000 --reload
