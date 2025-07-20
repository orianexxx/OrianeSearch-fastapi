#!/bin/bash

# Script to copy all original documentation files to the audit snapshot directory
# This preserves the full filename for traceability

AUDIT_DIR="docs/_audit/original"
FILE_LIST="docs/_audit/original_file_list.txt"

while IFS= read -r file_path; do
    if [ -f "$file_path" ]; then
        # Extract filename from full path
        filename=$(basename "$file_path")
        # Get the directory structure relative to project root
        relative_path=${file_path#$(pwd)/}
        # Create a safe filename by replacing / with __
        safe_filename=${relative_path//\//__}
        
        echo "Copying $file_path to $AUDIT_DIR/$safe_filename"
        cp "$file_path" "$AUDIT_DIR/$safe_filename"
    else
        echo "Warning: File not found: $file_path"
    fi
done < "$FILE_LIST"

echo "Documentation snapshot complete!"
