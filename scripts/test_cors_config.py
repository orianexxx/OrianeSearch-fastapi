#!/usr/bin/env python3
"""
Test script to verify CORS configuration is properly loaded and configured.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_cors_configuration():
    """Test and verify CORS configuration."""
    print("🧪 Testing CORS Configuration...")
    print("=" * 50)
    
    # Load environment variables from .env file
    env_path = project_root / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded environment from: {env_path}")
    else:
        print(f"❌ .env file not found at: {env_path}")
        return False
    
    # Test environment variable loading
    cors_origins_env = os.getenv('BACKEND_CORS_ORIGINS')
    print(f"\n🌐 Environment Variable BACKEND_CORS_ORIGINS:")
    print(f"   {cors_origins_env}")
    
    if not cors_origins_env:
        print("❌ BACKEND_CORS_ORIGINS not found in environment!")
        return False
    
    # Parse origins
    origins_list = [origin.strip() for origin in cors_origins_env.split(',')]
    print(f"\n📋 Parsed CORS Origins ({len(origins_list)} total):")
    for i, origin in enumerate(origins_list, 1):
        print(f"   {i}. {origin}")
    
    # Test settings loading
    try:
        from app.core.config import get_settings
        settings = get_settings()
        
        print(f"\n⚙️  Settings Configuration:")
        print(f"   Project: {settings.PROJECT_NAME}")
        print(f"   Version: {settings.VERSION}")
        print(f"   Environment: {settings.ENVIRONMENT}")
        print(f"   CORS Origins String: {settings.BACKEND_CORS_ORIGINS_STR}")
        print(f"   CORS Origins List: {settings.BACKEND_CORS_ORIGINS}")
        
        # Verify origins match
        if set(settings.BACKEND_CORS_ORIGINS) == set(origins_list):
            print("\n✅ Settings CORS origins match environment configuration!")
        else:
            print("\n❌ Settings CORS origins don't match environment configuration!")
            return False
            
    except Exception as e:
        print(f"\n❌ Error loading settings: {e}")
        return False
    
    # Check specific important origins
    important_origins = [
        "https://app.oriane.xyz",
        "https://dev.app.oriane.xyz", 
        "http://localhost:3000"
    ]
    
    print(f"\n🔍 Checking Important Origins:")
    all_important_found = True
    for origin in important_origins:
        if origin in origins_list:
            print(f"   ✅ {origin}")
        else:
            print(f"   ❌ {origin} - MISSING!")
            all_important_found = False
    
    # Test CORS middleware configuration
    try:
        from fastapi.middleware.cors import CORSMiddleware
        print(f"\n🛡️  CORS Middleware Available: ✅")
        
        # Simulate the middleware configuration from main.py
        if settings.BACKEND_CORS_ORIGINS:
            cors_config = {
                "allow_origins": [str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
                "allow_credentials": True,
                "allow_methods": ["*"],
                "allow_headers": ["*"]
            }
            print(f"   Configured Origins: {len(cors_config['allow_origins'])}")
            print(f"   Allow Credentials: {cors_config['allow_credentials']}")
            print(f"   Allow Methods: {cors_config['allow_methods']}")
            print(f"   Allow Headers: {cors_config['allow_headers']}")
        else:
            print("   ❌ No CORS origins to configure!")
            return False
            
    except ImportError as e:
        print(f"\n❌ CORS Middleware import error: {e}")
        return False
    
    # Final result
    if all_important_found and cors_origins_env and settings.BACKEND_CORS_ORIGINS:
        print(f"\n🎉 CORS Configuration Test: PASSED ✅")
        print(f"   - Environment variables loaded correctly")
        print(f"   - Settings parsed correctly") 
        print(f"   - All important origins configured")
        print(f"   - Ready for production deployment")
        return True
    else:
        print(f"\n❌ CORS Configuration Test: FAILED")
        return False

if __name__ == "__main__":
    success = test_cors_configuration()
    sys.exit(0 if success else 1)
