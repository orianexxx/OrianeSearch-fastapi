#!/bin/bash

set -e

# Documentation build script for OrianeSearch
# This script builds the MkDocs documentation site

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "🏗️  Building documentation..."
echo "Project root: $PROJECT_ROOT"

# Change to project root directory
cd "$PROJECT_ROOT"

# Check if mkdocs.yml exists
if [[ ! -f "mkdocs.yml" ]]; then
    echo "❌ Error: mkdocs.yml not found in project root"
    exit 1
fi

# Check if docs directory exists
if [[ ! -d "docs" ]]; then
    echo "❌ Error: docs directory not found"
    exit 1
fi

# Install dependencies if not already installed
if ! command -v mkdocs &> /dev/null; then
    echo "📦 MkDocs not found, installing documentation dependencies..."
    python3 -m pip install -r requirements.txt
fi

# Build the documentation
echo "🔨 Building MkDocs site..."
mkdocs build --clean --strict --verbose

# Check if build was successful
if [[ -d "site" ]]; then
    echo "✅ Documentation built successfully!"
    echo "📁 Site generated in: $PROJECT_ROOT/site"
    
    # Display some basic info about the build
    SITE_SIZE=$(du -sh site | cut -f1)
    NUM_FILES=$(find site -type f | wc -l)
    echo "📊 Build stats:"
    echo "   • Site size: $SITE_SIZE"
    echo "   • Files generated: $NUM_FILES"
else
    echo "❌ Documentation build failed!"
    exit 1
fi

echo "🎉 Documentation build completed successfully!"
