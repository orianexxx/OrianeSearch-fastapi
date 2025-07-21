#!/usr/bin/env python3
"""
Script to verify and update CORS configuration for OrianeSearch FastAPI application.
"""

import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.config import get_settings

def verify_cors_configuration():
    """Verify the current CORS configuration."""
    print("🔍 Verifying CORS Configuration...")
    print("=" * 50)
    
    try:
        settings = get_settings()
        
        print(f"📋 Project: {settings.PROJECT_NAME}")
        print(f"🌐 Environment: {settings.ENVIRONMENT}")
        print(f"🔧 Version: {settings.VERSION}")
        print()
        
        print("🌍 Current CORS Origins:")
        if settings.BACKEND_CORS_ORIGINS:
            for i, origin in enumerate(settings.BACKEND_CORS_ORIGINS, 1):
                print(f"  {i}. {origin}")
        else:
            print("  ❌ No CORS origins configured!")
        
        print()
        
        # Recommended origins for production
        recommended_origins = [
            "https://app.oriane.xyz",           # Main production domain
            "https://dev.app.oriane.xyz",      # Development/staging domain
            "https://api.oriane.xyz",          # API domain if different
            "http://localhost:3000",           # React development
            "http://localhost:8080",           # Alternative development
            "http://localhost:5173",           # Vite development
            "http://localhost:4173",           # Vite preview
        ]
        
        print("💡 Recommended CORS Origins:")
        for i, origin in enumerate(recommended_origins, 1):
            status = "✅" if origin in settings.BACKEND_CORS_ORIGINS else "❌"
            print(f"  {status} {i}. {origin}")
        
        print()
        
        # Check for missing critical domains
        missing_origins = []
        for origin in recommended_origins:
            if origin not in settings.BACKEND_CORS_ORIGINS:
                missing_origins.append(origin)
        
        if missing_origins:
            print("⚠️  Missing recommended origins:")
            for origin in missing_origins:
                print(f"     - {origin}")
        else:
            print("✅ All recommended origins are configured!")
        
        print()
        print("📝 Current .env CORS setting:")
        print(f'BACKEND_CORS_ORIGINS={",".join(settings.BACKEND_CORS_ORIGINS)}')
        
        return True
        
    except Exception as e:
        print(f"❌ Error verifying CORS configuration: {e}")
        return False

if __name__ == "__main__":
    verify_cors_configuration()
