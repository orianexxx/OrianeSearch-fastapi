#!/bin/bash

# Commit script for CHANGELOG update and recent changes
# Author: Alex Colls

set -e

echo "📝 Adding CHANGELOG and committing recent changes..."
echo "=================================================="

# Add all changes
echo "📦 Staging all changes..."
git add .

# Show what will be committed
echo "📋 Changes to be committed:"
git --no-pager diff --cached --name-status

# Commit with descriptive message
echo "💾 Committing changes..."
git commit -m "docs: add CHANGELOG.md and update testing infrastructure

- Add comprehensive CHANGELOG.md documenting project history
- Simplify health check testing in run-tests.sh
- Add install_sdk.sh script for automated submodule management  
- Add simple-test.sh for basic API endpoint validation
- Remove obsolete cleanup-volumes.sh script

These changes improve project documentation, testing infrastructure,
and maintenance workflows for better development experience."

echo "✅ Changes committed successfully!"
echo ""
echo "📊 Latest commit:"
git --no-pager log --oneline -1
