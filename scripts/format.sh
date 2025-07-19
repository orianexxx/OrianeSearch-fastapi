#!/bin/bash

# Code formatting and linting script

set -e

echo "🎨 Formatting and linting code..."

# Check if virtual environment exists and activate it
if [ -d "venv" ]; then
    echo "🔧 Activating virtual environment..."
    source venv/bin/activate
fi

# Install development dependencies if not present
pip install black isort flake8 > /dev/null 2>&1

echo "📝 Running isort (import sorting)..."
isort app/ --profile black

echo "🖤 Running black (code formatting)..."
black app/ --line-length 88

echo "🔍 Running flake8 (linting)..."
flake8 app/ --max-line-length=88 --extend-ignore=E203,W503

echo "✅ Code formatting and linting complete!"
