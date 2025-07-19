# API Examples

This document provides practical examples of how to use the OrianeSearch API.

## Authentication Examples

### Using API Key

```bash
curl -X GET "http://localhost:8000/api/v1/health/detailed" \
  -H "X-API-Key: your-api-key"
```

### Using JWT Token

```bash
# Login first
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -u "demo:demo123" \
  -H "Content-Type: application/json"

# Use the returned token
curl -X GET "http://localhost:8000/api/v1/health/detailed" \
  -H "Authorization: Bearer eyJ..."
```

## Content Upload Examples

### Upload Single Image

```bash
curl -X POST "http://localhost:8000/api/v1/image/user123" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/image.jpg"
```

**Response:**
```json
{
  "message": "Image uploaded and processed successfully.",
  "image_id": "550e8400-e29b-41d4-a716-446655440000",
  "image_url": "https://bucket.s3.amazonaws.com/users/user123/img/550e8400-e29b-41d4-a716-446655440000.png",
  "status": "stored"
}
```

### Upload Multiple Images (Batch)

```bash
curl -X POST "http://localhost:8000/api/v1/images/batch/user123" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: multipart/form-data" \
  -F "files=@/path/to/image1.jpg" \
  -F "files=@/path/to/image2.jpg" \
  -F "files=@/path/to/image3.jpg"
```

### Upload Video

```bash
curl -X POST "http://localhost:8000/api/v1/video/user123" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/video.mp4"
```

## Search Examples

### Search by Text

```bash
curl -X POST "http://localhost:8000/api/v1/search/text?limit=10" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "a cat playing with a ball"}'
```

**Response:**
```json
[
  {
    "id": "frame_001",
    "score": 0.95,
    "content_type": "video_frame",
    "metadata": {
      "video_id": "video_123",
      "frame_number": 42,
      "timestamp": 1.68,
      "s3_url": "https://bucket.s3.amazonaws.com/frames/video_123/frame_001.png"
    }
  }
]
```

### Search by Image

```bash
curl -X POST "http://localhost:8000/api/v1/search/image?limit=5" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/query_image.jpg"
```

### Search User Content by Image

```bash
curl -X POST "http://localhost:8000/api/v1/user-content/search-by-image" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "image_id": "550e8400-e29b-41d4-a716-446655440000",
    "limit": 10
  }'
```

## Python Client Examples

### Upload and Search Workflow

```python
import requests
import json
from pathlib import Path

class OrianeSearchClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip('/')
        self.headers = {'X-API-Key': api_key}
    
    def upload_image(self, user_id: str, image_path: str):
        url = f"{self.base_url}/api/v1/image/{user_id}"
        with open(image_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, headers=self.headers, files=files)
        return response.json()
    
    def search_by_text(self, prompt: str, limit: int = 10):
        url = f"{self.base_url}/api/v1/search/text?limit={limit}"
        data = {'prompt': prompt}
        response = requests.post(url, headers=self.headers, json=data)
        return response.json()
    
    def search_by_image(self, image_path: str, limit: int = 10):
        url = f"{self.base_url}/api/v1/search/image?limit={limit}"
        with open(image_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, headers=self.headers, files=files)
        return response.json()

# Usage example
client = OrianeSearchClient(
    base_url="http://localhost:8000",
    api_key="your-api-key"
)

# Upload an image
result = client.upload_image("user123", "path/to/image.jpg")
print(f"Uploaded: {result['image_id']}")

# Search by text
results = client.search_by_text("a dog running in the park")
print(f"Found {len(results)} matches")

# Search by image
results = client.search_by_image("path/to/query.jpg")
for result in results:
    print(f"Match: {result['id']} (score: {result['score']})")
```

### Async Python Client

```python
import aiohttp
import asyncio
from typing import List, Dict, Any

class AsyncOrianeSearchClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip('/')
        self.headers = {'X-API-Key': api_key}
    
    async def upload_image(self, session: aiohttp.ClientSession, 
                          user_id: str, image_path: str) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/image/{user_id}"
        with open(image_path, 'rb') as f:
            data = aiohttp.FormData()
            data.add_field('file', f)
            async with session.post(url, headers=self.headers, data=data) as resp:
                return await resp.json()
    
    async def search_by_text(self, session: aiohttp.ClientSession,
                           prompt: str, limit: int = 10) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/api/v1/search/text?limit={limit}"
        data = {'prompt': prompt}
        async with session.post(url, headers=self.headers, json=data) as resp:
            return await resp.json()

# Usage
async def main():
    client = AsyncOrianeSearchClient(
        base_url="http://localhost:8000",
        api_key="your-api-key"
    )
    
    async with aiohttp.ClientSession() as session:
        # Upload multiple images concurrently
        upload_tasks = [
            client.upload_image(session, "user123", f"image_{i}.jpg")
            for i in range(5)
        ]
        upload_results = await asyncio.gather(*upload_tasks)
        
        # Search with multiple queries
        search_tasks = [
            client.search_by_text(session, query)
            for query in ["cat", "dog", "car", "tree"]
        ]
        search_results = await asyncio.gather(*search_tasks)

# Run async example
# asyncio.run(main())
```

## JavaScript/Node.js Examples

### Basic Client

```javascript
const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');

class OrianeSearchClient {
    constructor(baseUrl, apiKey) {
        this.baseUrl = baseUrl.replace(/\/$/, '');
        this.headers = { 'X-API-Key': apiKey };
    }
    
    async uploadImage(userId, imagePath) {
        const url = `${this.baseUrl}/api/v1/image/${userId}`;
        const form = new FormData();
        form.append('file', fs.createReadStream(imagePath));
        
        const response = await axios.post(url, form, {
            headers: {
                ...this.headers,
                ...form.getHeaders()
            }
        });
        return response.data;
    }
    
    async searchByText(prompt, limit = 10) {
        const url = `${this.baseUrl}/api/v1/search/text?limit=${limit}`;
        const response = await axios.post(url, 
            { prompt }, 
            { headers: this.headers }
        );
        return response.data;
    }
    
    async searchByImage(imagePath, limit = 10) {
        const url = `${this.baseUrl}/api/v1/search/image?limit=${limit}`;
        const form = new FormData();
        form.append('file', fs.createReadStream(imagePath));
        
        const response = await axios.post(url, form, {
            headers: {
                ...this.headers,
                ...form.getHeaders()
            }
        });
        return response.data;
    }
}

// Usage
const client = new OrianeSearchClient(
    'http://localhost:8000',
    'your-api-key'
);

// Upload and search example
async function example() {
    try {
        // Upload image
        const uploadResult = await client.uploadImage('user123', 'path/to/image.jpg');
        console.log('Uploaded:', uploadResult.image_id);
        
        // Search by text
        const textResults = await client.searchByText('a beautiful sunset');
        console.log(`Found ${textResults.length} matches for text search`);
        
        // Search by image
        const imageResults = await client.searchByImage('path/to/query.jpg');
        console.log(`Found ${imageResults.length} matches for image search`);
        
    } catch (error) {
        console.error('Error:', error.response?.data || error.message);
    }
}

// example();
```

## Error Handling Examples

### Common Error Responses

**Authentication Error (401):**
```json
{
  "detail": "Invalid API key"
}
```

**Rate Limiting Error (429):**
```json
{
  "detail": "Rate limit exceeded. Try again in 60 seconds."
}
```

**Validation Error (422):**
```json
{
  "detail": [
    {
      "loc": ["body", "prompt"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### Python Error Handling

```python
import requests
from requests.exceptions import RequestException

def safe_api_call(client, func, *args, **kwargs):
    try:
        response = func(*args, **kwargs)
        return response
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            print("Authentication failed - check your API key")
        elif e.response.status_code == 429:
            print("Rate limit exceeded - please wait before retrying")
        elif e.response.status_code == 422:
            print("Validation error:", e.response.json())
        else:
            print(f"HTTP error {e.response.status_code}: {e.response.text}")
    except RequestException as e:
        print(f"Network error: {e}")
    return None

# Usage
result = safe_api_call(
    client, 
    client.search_by_text, 
    "search query"
)
if result:
    print("Search successful:", result)
```

### JavaScript Error Handling

```javascript
async function safeApiCall(apiFunc, ...args) {
    try {
        const result = await apiFunc(...args);
        return result;
    } catch (error) {
        if (error.response) {
            const { status, data } = error.response;
            switch (status) {
                case 401:
                    console.error('Authentication failed - check your API key');
                    break;
                case 429:
                    console.error('Rate limit exceeded - please wait before retrying');
                    break;
                case 422:
                    console.error('Validation error:', data.detail);
                    break;
                default:
                    console.error(`HTTP error ${status}:`, data);
            }
        } else {
            console.error('Network error:', error.message);
        }
        return null;
    }
}

// Usage
const result = await safeApiCall(
    client.searchByText.bind(client),
    'search query'
);
if (result) {
    console.log('Search successful:', result);
}
```
