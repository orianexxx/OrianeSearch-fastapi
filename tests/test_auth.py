#!/usr/bin/env python3
"""
Authentication system test script.
"""
import asyncio
import requests
import json
from pprint import pprint

BASE_URL = "http://localhost:8000/api/v1"


def test_api_key_auth():
    """Test API key authentication."""
    print("🔑 Testing API key authentication...")
    
    # Test without API key (should fail)
    response = requests.get(f"{BASE_URL}/health/")
    print(f"Without API key: {response.status_code}")
    
    # Test with API key (should work if you set API_KEY in .env)
    headers = {"X-API-Key": "your-api-key-change-this-in-production"}
    response = requests.get(f"{BASE_URL}/health/", headers=headers)
    print(f"With API key: {response.status_code}")
    print()


def test_jwt_auth():
    """Test JWT authentication flow."""
    print("🎟️ Testing JWT authentication...")
    
    # Test login
    login_url = f"{BASE_URL}/auth/login"
    
    # Use demo credentials (demo:demo123)
    response = requests.post(
        login_url,
        auth=("demo", "demo123")
    )
    
    print(f"Login response: {response.status_code}")
    if response.status_code == 200:
        tokens = response.json()
        print("Tokens received:")
        pprint(tokens)
        
        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]
        
        # Test protected endpoint with JWT
        headers = {"Authorization": f"Bearer {access_token}"}
        me_response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        print(f"\nUser info response: {me_response.status_code}")
        if me_response.status_code == 200:
            print("User info:")
            pprint(me_response.json())
        
        # Test token refresh
        refresh_response = requests.post(
            f"{BASE_URL}/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        print(f"\nToken refresh response: {refresh_response.status_code}")
        if refresh_response.status_code == 200:
            new_token = refresh_response.json()
            print("New access token:")
            pprint(new_token)
    else:
        print("Login failed:")
        print(response.text)
    
    print()


def test_rate_limiting():
    """Test rate limiting."""
    print("🚦 Testing rate limiting...")
    
    # Make multiple requests quickly
    success_count = 0
    rate_limited_count = 0
    
    for i in range(105):  # More than the default limit
        response = requests.get(f"{BASE_URL}/health/")
        if response.status_code == 200:
            success_count += 1
        elif response.status_code == 429:
            rate_limited_count += 1
            print(f"Rate limited on request {i + 1}")
            break
    
    print(f"Successful requests: {success_count}")
    print(f"Rate limited requests: {rate_limited_count}")
    print()


def test_security_headers():
    """Test security headers."""
    print("🛡️ Testing security headers...")
    
    response = requests.get(f"{BASE_URL}/health/")
    
    security_headers = [
        "X-Content-Type-Options",
        "X-Frame-Options", 
        "X-XSS-Protection",
        "Strict-Transport-Security",
        "Referrer-Policy",
        "Content-Security-Policy"
    ]
    
    for header in security_headers:
        if header in response.headers:
            print(f"✅ {header}: {response.headers[header]}")
        else:
            print(f"❌ {header}: Missing")
    
    print()


if __name__ == "__main__":
    print("🚀 Starting authentication and security tests...")
    print("Make sure the server is running on http://localhost:8000")
    print()
    
    try:
        # Test health endpoint first
        response = requests.get("http://localhost:8000/health", timeout=5)
        print(f"Server health check: {response.status_code}")
        print()
        
        test_security_headers()
        test_api_key_auth()
        test_jwt_auth()
        test_rate_limiting()
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
    
    print("🏁 Tests completed!")
