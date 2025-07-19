#!/usr/bin/env python3
"""
Export OpenAPI specification from FastAPI application.
This script generates the OpenAPI JSON schema for API documentation.
"""

import json
import sys
import os
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent.parent / "app"
sys.path.insert(0, str(app_dir.resolve()))

def export_openapi():
    """Export OpenAPI specification from FastAPI app."""
    try:
        from main import create_app
        
        # Create app instance
        app = create_app()
        
        # Get OpenAPI schema
        openapi_schema = app.openapi()
        
        # Pretty print JSON
        return json.dumps(openapi_schema, indent=2, ensure_ascii=False)
        
    except ImportError as e:
        print(f"Error importing app: {e}", file=sys.stderr)
        print("Make sure you're in the project root directory and all dependencies are installed.", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Error generating OpenAPI schema: {e}", file=sys.stderr)
        return None

def save_openapi(output_path: str = None):
    """Save OpenAPI specification to file."""
    if output_path is None:
        output_path = Path(__file__).parent.parent / "docs" / "api" / "openapi.json"
    
    openapi_json = export_openapi()
    if openapi_json is None:
        return False
    
    try:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(openapi_json)
        
        print(f"OpenAPI specification saved to: {output_path}")
        return True
        
    except Exception as e:
        print(f"Error saving OpenAPI specification: {e}", file=sys.stderr)
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        output_file = sys.argv[1]
        success = save_openapi(output_file)
    else:
        success = save_openapi()
    
    sys.exit(0 if success else 1)
