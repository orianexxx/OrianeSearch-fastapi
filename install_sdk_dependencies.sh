#!/bin/bash

# Installation script for Oriane Extraction SDK and dependencies
# This script installs the SDK requirements and the SDK itself in editable mode

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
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

print_status "🔧 Installing Oriane Extraction SDK and dependencies..."
echo

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_error "Virtual environment not found. Please run './install.sh' first."
    exit 1
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Check if extraction_sdk directory exists
if [ ! -d "extraction_sdk" ]; then
    print_error "extraction_sdk directory not found."
    print_error "Please ensure the Oriane Extraction SDK is available in the extraction_sdk/ directory."
    exit 1
fi

# Install extraction SDK requirements
if [ -f "extraction_sdk/requirements.txt" ]; then
    print_status "Installing SDK dependencies from requirements.txt..."
    pip install -r extraction_sdk/requirements.txt
    print_success "SDK dependencies installed successfully"
else
    print_warning "extraction_sdk/requirements.txt not found, skipping SDK requirements"
fi

# Install extraction SDK in editable mode
if [ -f "extraction_sdk/pyproject.toml" ] || [ -f "extraction_sdk/setup.py" ]; then
    print_status "Installing extraction SDK in editable mode..."
    pip install -e extraction_sdk/
    print_success "SDK installed successfully in editable mode"
else
    print_warning "No pyproject.toml or setup.py found in extraction_sdk/, skipping SDK installation"
fi

echo
print_success "✅ Extraction SDK setup completed successfully!"
print_status "You can now use the SDK in your FastAPI application."

