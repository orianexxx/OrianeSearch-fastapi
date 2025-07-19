#!/bin/bash

# This script updates the OrianeExtractionSDK git submodule to the latest version.

set -e

# Navigate to the project root directory
cd "$(dirname "$0")/.."

# Update the submodule to the latest version
echo "Updating the extraction_sdk submodule..."
git submodule update --remote extraction_sdk

echo "Staging the updated submodule..."
git add extraction_sdk

echo "Committing the changes..."
commit_message="Update extraction_sdk submodule to latest version: $(date '+%Y-%m-%d %H:%M:%S')"
git commit -m "$commit_message"

echo "Submodule update complete."

