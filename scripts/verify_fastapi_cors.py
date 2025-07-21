#!/usr/bin/env python3
"""
Script to verify that the FastAPI application correctly configures CORS middleware.
"""

import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def verify_fastapi_cors():
    """Verify FastAPI CORS middleware configuration."""
    print("🚀 Verifying FastAPI CORS Middleware Configuration...")
    print("=" * 60)
    
    try:
        # Test if we can import and create the app
        from app.main import create_app
        app = create_app()
        
        print("✅ FastAPI application created successfully")
        print(f"📋 App title: {app.title}")
        print(f"📋 App version: {app.version}")
        
        # Check middleware stack
        print(f"\n🛡️  Middleware Stack ({len(app.user_middleware)} middleware):")
        cors_found = False
        
        for i, middleware in enumerate(app.user_middleware):
            middleware_name = middleware.cls.__name__
            print(f"   {i+1}. {middleware_name}")
            
            if middleware_name == "CORSMiddleware":
                cors_found = True
                print(f"      ✅ CORS Middleware found!")
                
                # Extract CORS configuration
                options = middleware.options
                if options and 'allow_origins' in options:
                    origins = options['allow_origins']
                    print(f"      📋 Allowed Origins ({len(origins)} total):")
                    for j, origin in enumerate(origins):
                        print(f"         {j+1}. {origin}")
                    
                    print(f"      📋 Allow Credentials: {options.get('allow_credentials', False)}")
                    print(f"      📋 Allow Methods: {options.get('allow_methods', [])}")
                    print(f"      📋 Allow Headers: {options.get('allow_headers', [])}")
                else:
                    print(f"      ⚠️  No allow_origins configuration found in middleware")
        
        if not cors_found:
            print("❌ CORS Middleware not found in middleware stack!")
            return False
        
        # Test configuration loading
        from app.core.config import get_settings
        settings = get_settings()
        
        print(f"\n⚙️  Configuration Check:")
        print(f"   CORS Origins: {len(settings.BACKEND_CORS_ORIGINS)} configured")
        
        if settings.BACKEND_CORS_ORIGINS:
            print(f"   Important Origins Check:")
            production_domains = [origin for origin in settings.BACKEND_CORS_ORIGINS if 'oriane.xyz' in origin]
            development_domains = [origin for origin in settings.BACKEND_CORS_ORIGINS if 'localhost' in origin]
            
            print(f"      📺 Production domains: {len(production_domains)}")
            for domain in production_domains:
                print(f"         - {domain}")
            
            print(f"      💻 Development domains: {len(development_domains)}")
            for domain in development_domains:
                print(f"         - {domain}")
        
        # Check if configuration is production-ready
        production_ready = True
        required_production_origins = ["https://app.oriane.xyz", "https://dev.app.oriane.xyz"]
        
        for required_origin in required_production_origins:
            if required_origin not in settings.BACKEND_CORS_ORIGINS:
                print(f"⚠️  Missing required production origin: {required_origin}")
                production_ready = False
        
        print(f"\n🎯 Production Readiness: {'✅ READY' if production_ready else '⚠️  NEEDS ATTENTION'}")
        
        print(f"\n🎉 FastAPI CORS Verification: {'PASSED ✅' if cors_found and settings.BACKEND_CORS_ORIGINS else 'FAILED ❌'}")
        
        return cors_found and len(settings.BACKEND_CORS_ORIGINS) > 0
        
    except Exception as e:
        print(f"❌ Error verifying FastAPI CORS configuration: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = verify_fastapi_cors()
    sys.exit(0 if success else 1)
