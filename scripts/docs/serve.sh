#!/bin/bash

set -e

# Documentation serve script for OrianeSearch
# This script serves the MkDocs documentation locally for development

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "🚀 Starting documentation development server..."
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

# Default values
HOST="127.0.0.1"
PORT="8000"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --host)
            HOST="$2"
            shift 2
            ;;
        --port)
            PORT="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [--host HOST] [--port PORT]"
            echo "  --host HOST    Host to bind to (default: 127.0.0.1)"
            echo "  --port PORT    Port to bind to (default: 8000)"
            echo "  -h, --help     Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use -h or --help for usage information"
            exit 1
            ;;
    esac
done

echo "📡 Starting MkDocs development server..."
echo "   • Host: $HOST"
echo "   • Port: $PORT"
echo "   • URL: http://$HOST:$PORT"
echo ""
echo "📝 The server will automatically reload when you make changes to the documentation."
echo "   Press Ctrl+C to stop the server."
echo ""

# Start the development server
mkdocs serve --dev-addr "$HOST:$PORT"
