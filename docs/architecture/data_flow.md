# Data Flow

This document describes how data flows through the OrianeSearch system.

## Request Flow

### 1. Content Upload Flow

```
Client → FastAPI → Authentication → File Validation → S3 Upload → Embedding Generation → Qdrant Storage → Response
```

**Steps:**
1. Client uploads image/video via `/api/v1/image/{user_id}` or `/api/v1/video/{user_id}`
2. FastAPI validates authentication (JWT/API key)
3. File validation and format conversion (RGB for images)
4. Async upload to S3 storage
5. Background task generates embeddings via OrianeExtractionSDK
6. Vector embeddings stored in Qdrant collections (`user_images`, `user_videos`)
7. Success response with S3 URL and metadata

### 2. Search Flow

```
Client → FastAPI → Authentication → Query Processing → Embedding Generation → Vector Search → Results Ranking → Response
```

**Steps:**
1. Client submits search via `/api/v1/search/image` or `/api/v1/search/text`
2. Authentication and rate limiting validation
3. Query preprocessing (image resizing, text tokenization)
4. Embedding generation for search query
5. Vector similarity search against `watched_frames` collection
6. Results ranked by cosine similarity score
7. Metadata enrichment and response formatting

## Data Processing Pipeline

### Video Processing Pipeline

```
Video Upload → Frame Extraction → Deduplication → Embedding Generation → Batch Storage
```

1. **Video Reception**: Client uploads video file
2. **Background Task**: Celery worker processes video asynchronously
3. **Frame Extraction**: Extract frames at configurable intervals
4. **Scene Detection**: Identify unique scenes and deduplicate frames
5. **Embedding Generation**: Generate CLIP embeddings for each unique frame
6. **Batch Storage**: Store embeddings in Qdrant with video metadata
7. **Cleanup**: Remove temporary files and update processing status

### Batch Processing Pipeline

```
Batch Request → Queue Distribution → Parallel Processing → Aggregation → Response
```

1. **Batch Submission**: Client submits multiple items via `/api/v1/images/batch/{user_id}`
2. **Task Distribution**: Split into individual Celery tasks
3. **Parallel Processing**: Process multiple items concurrently
4. **Progress Tracking**: Update batch status in Redis
5. **Result Aggregation**: Collect results from all tasks
6. **Final Response**: Return batch completion status and individual results

## Database Interactions

### Qdrant Collections

1. **user_images**: User-uploaded images
   - Vector size: 384 (MiniLM embeddings)
   - Metadata: user_id, image_id, s3_url, upload_timestamp

2. **user_videos**: User-uploaded video metadata
   - Vector size: 384
   - Metadata: user_id, video_id, s3_url, duration, frame_count

3. **watched_frames**: Processed video frames for search
   - Vector size: 384
   - Metadata: video_id, frame_number, timestamp, scene_id

### S3 Storage Structure

```
bucket/
├── users/{user_id}/
│   ├── img/{image_id}.png
│   └── vid/{video_id}.mp4
└── frames/{video_id}/
    ├── frame_001.png
    ├── frame_002.png
    └── ...
```

## External Integrations

### AWS S3 Integration
- **Upload Flow**: Presigned URLs for secure uploads
- **Access Flow**: Presigned URLs for time-limited access
- **Cleanup Flow**: Lifecycle policies for temporary files

### OrianeExtractionSDK Integration
- **Initialization**: Async SDK initialization with GPU/CPU fallback
- **Processing**: Batch embedding generation with progress callbacks
- **Error Handling**: Graceful degradation and retry logic

### Redis Integration
- **Session Storage**: JWT token management and user sessions
- **Task Queue**: Celery broker for background tasks
- **Rate Limiting**: Request counting and throttling
- **Caching**: Temporary storage for batch processing status

## Error Handling Flow

### API Level Error Handling

```
Request → Validation → Business Logic → Exception → HTTP Response
```

1. **Input Validation**: Pydantic models validate request data
2. **Authentication Errors**: 401/403 responses for auth failures
3. **Business Logic Errors**: Service-specific exceptions
4. **HTTP Exception Mapping**: Convert exceptions to appropriate HTTP status codes
5. **Error Response**: Standardized error response format

### Background Task Error Handling

```
Task Execution → Exception → Retry Logic → Dead Letter Queue → Notification
```

1. **Task Failure**: Background task encounters error
2. **Retry Logic**: Exponential backoff retry strategy
3. **Max Retries**: Move to dead letter queue after max attempts
4. **Error Logging**: Structured logging with context
5. **Client Notification**: Update task status for client polling

### Service-Level Error Handling

- **Qdrant Errors**: Connection timeouts, indexing failures
- **S3 Errors**: Upload failures, access denied, quota exceeded
- **SDK Errors**: Model loading failures, processing errors
- **Redis Errors**: Connection issues, memory limits

Each service implements circuit breaker patterns and graceful degradation strategies.
