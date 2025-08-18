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

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}📦 Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${BLUE}🔧 Activating virtual environment...${NC}"
source venv/bin/activate

# Install/update dependencies
echo -e "${BLUE}📥 Installing dependencies...${NC}"
pip install -r requirements.txt

# Set environment variables
export PYTHONPATH="${PWD}:${PYTHONPATH}"

# Start the server
echo -e "${GREEN}🌟 Starting FastAPI server...${NC}"
echo -e "${BLUE}📍 Server will be available at: http://localhost:8000${NC}"
echo -e "${BLUE}📚 API docs will be available at: http://localhost:8000/docs${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop the server${NC}"
echo ""

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
