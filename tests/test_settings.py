#!/usr/bin/env python3

import os
import sys

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath('.'))

# Set test environment variables
os.environ.update({
    'AWS_ACCESS_KEY_ID': 'test_access_key',
    'AWS_SECRET_ACCESS_KEY': 'test_secret_key',
    'AWS_REGION': 'us-east-1',
    'QDRANT_URL': 'http://localhost:6333',
    'QDRANT_KEY': 'test-qdrant-key',
    'SECRET_KEY': 'test-secret-key',
    'BACKEND_CORS_ORIGINS': 'http://localhost:3000,http://localhost:8080',
    'REDIS_URL': 'redis://localhost:6379/0',
    'CELERY_BROKER_URL': 'redis://localhost:6379/0',
    'CELERY_RESULT_BACKEND': 'redis://localhost:6379/0'
})

# First test - check what environment variables exist
for key in os.environ:
    if 'CORS' in key or 'CELERY' in key:
        print(f"{key} = {repr(os.environ[key])}")

# Now test with the actual fixed Settings class
from app.core.config import Settings

try:
    settings = Settings()
    print("\nSettings created successfully!")
    print(f"CORS Origins: {settings.BACKEND_CORS_ORIGINS}")
    print(f"Redis URL: {settings.REDIS_URL}")
except Exception as e:
    print(f"\nError creating settings: {e}")
    import traceback
    traceback.print_exc()
