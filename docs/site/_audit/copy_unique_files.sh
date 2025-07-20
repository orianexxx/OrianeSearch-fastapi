#!/bin/bash

# Script to copy all original documentation files to the audit snapshot directory
# This preserves the full filename for traceability

AUDIT_DIR="docs/_audit/original"
FILE_LIST="docs/_audit/complete_file_list.txt"

while IFS= read -r file_path; do
    if [ -f "$file_path" ]; then
        # Extract filename and directory structure
        relative_path=${file_path#$(pwd)/}
        # Replace / with __ for a unique file hierarchy representation
        safe_filename=${relative_path//\//__}
        
        echo "Copying $file_path to $AUDIT_DIR/$safe_filename"
        cp "$file_path" "$AUDIT_DIR/$safe_filename"
    else
        echo "Warning: File not found: $file_path"
    fi
done < "$FILE_LIST"

echo "Documentation snapshot complete!"
