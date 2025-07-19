# Common Issues and Troubleshooting

This document covers common issues that users might encounter with the OrianeSearch application and their resolutions.

## Authentication Issues

### Issue: Invalid API Key Error
**Symptoms**: Receiving 401 Unauthorized responses with "Invalid API key" message.

**Resolution Steps**:
1. Verify your API key is correctly set in the request headers:
   ```bash
   curl -H "X-API-Key: your-api-key-here" https://api.orianesearch.example.com/health
   ```
2. Check if the API key is active and not expired
3. Ensure the API key has the necessary permissions for the requested endpoint
4. Confirm the API key format is correct (no extra whitespace or characters)

### Issue: JWT Token Expired
**Symptoms**: Receiving 401 responses with "Token expired" message.

**Resolution Steps**:
1. Refresh your JWT token before it expires:
   ```bash
   curl -X POST "https://api.orianesearch.example.com/api/v1/auth/refresh" \
        -H "Authorization: Bearer $REFRESH_TOKEN"
   ```
2. Implement automatic token refresh in your client application
3. Check token expiry time before making API calls
4. Store refresh tokens securely and use them to obtain new access tokens

## Rate Limiting Issues

### Issue: Rate Limit Exceeded
**Symptoms**: Receiving 429 "Too Many Requests" responses.

**Resolution Steps**:
1. Check rate limit headers in the response:
   ```bash
   X-RateLimit-Limit: 100
   X-RateLimit-Remaining: 0
   X-RateLimit-Reset: 1642248000
   ```
2. Implement exponential backoff in your client:
   ```python
   import time
   import requests
   
   def make_request_with_backoff(url, headers, max_retries=3):
       for attempt in range(max_retries):
           response = requests.get(url, headers=headers)
           if response.status_code == 429:
               retry_after = int(response.headers.get('Retry-After', 60))
               time.sleep(2 ** attempt + retry_after)
           else:
               return response
       return response
   ```
3. Distribute requests over time instead of bursts
4. Consider upgrading to a higher rate limit tier if available

## Database Connection Issues

### Issue: Database Connection Failed
**Symptoms**: Application logs show "Failed to connect to database" errors.

**Resolution Steps**:
1. Verify database connection parameters in your `.env` file:
   ```bash
   DATABASE_URL=postgresql://user:password@host:5432/database
   ```
2. Test database connectivity:
   ```bash
   psql $DATABASE_URL -c "SELECT version();"
   ```
3. Check if the database server is running:
   ```bash
   systemctl status postgresql
   ```
4. Verify firewall rules allow connections to the database port
5. Check database server logs for connection errors

### Issue: Qdrant Vector Database Unreachable
**Symptoms**: Vector search operations fail with connection timeouts.

**Resolution Steps**:
1. Verify Qdrant URL configuration:
   ```bash
   QDRANT_URL=http://qdrant-host:6333
   ```
2. Test Qdrant connectivity:
   ```bash
   curl http://qdrant-host:6333/collections
   ```
3. Check Qdrant service status:
   ```bash
   docker ps | grep qdrant
   # or
   kubectl get pods -l app=qdrant
   ```
4. Review Qdrant logs for errors:
   ```bash
   docker logs qdrant-container
   # or
   kubectl logs -l app=qdrant
   ```

## File Upload Issues

### Issue: File Upload Fails with 413 Payload Too Large
**Symptoms**: Large file uploads fail with HTTP 413 error.

**Resolution Steps**:
1. Check file size limits in your application configuration
2. Increase upload limits if necessary:
   ```python
   # In FastAPI configuration
   app = FastAPI(max_upload_size=50 * 1024 * 1024)  # 50MB
   ```
3. Implement chunked uploads for large files
4. Verify proxy/load balancer upload limits (nginx, CloudFlare, etc.)
5. Consider using pre-signed URLs for direct S3 uploads

### Issue: S3 Upload Permission Denied
**Symptoms**: Files fail to upload to S3 with access denied errors.

**Resolution Steps**:
1. Verify AWS credentials are correctly configured:
   ```bash
   aws sts get-caller-identity
   ```
2. Check S3 bucket permissions and policies
3. Ensure the IAM user/role has necessary S3 permissions:
   ```json
   {
       "Effect": "Allow",
       "Action": [
           "s3:PutObject",
           "s3:GetObject",
           "s3:DeleteObject"
       ],
       "Resource": "arn:aws:s3:::your-bucket-name/*"
   }
   ```
4. Verify S3 bucket exists and is in the correct region

## Search and Embedding Issues

### Issue: Poor Search Results Quality
**Symptoms**: Search results don't match expected relevance.

**Resolution Steps**:
1. Verify embedding model is appropriate for your data type
2. Check if embeddings are being generated correctly:
   ```bash
   curl -X POST "https://api.orianesearch.example.com/api/v1/v1/embeddings/" \
        -H "Content-Type: application/json" \
        -d '{"collection_name": "user_images", "embedding_id": "test-id"}'
   ```
3. Review vector similarity thresholds
4. Consider reindexing embeddings if the model has changed
5. Analyze search query preprocessing and normalization

### Issue: Embedding Generation Timeout
**Symptoms**: Requests timeout during embedding generation for large files.

**Resolution Steps**:
1. Increase request timeout settings
2. Implement asynchronous processing for large files
3. Use background tasks for embedding generation:
   ```python
   from fastapi import BackgroundTasks
   
   @app.post("/upload")
   async def upload_file(background_tasks: BackgroundTasks, file: UploadFile):
       # Store file first
       background_tasks.add_task(generate_embeddings, file_id)
       return {"status": "processing"}
   ```
4. Monitor embedding service resource usage and scale if needed

## Performance Issues

### Issue: High Response Times
**Symptoms**: API responses take longer than expected.

**Resolution Steps**:
1. Enable performance monitoring and check metrics:
   ```bash
   curl https://api.orianesearch.example.com/metrics
   ```
2. Analyze slow query logs from the database
3. Implement caching for frequently accessed data:
   ```python
   from functools import lru_cache
   
   @lru_cache(maxsize=1000)
   def get_cached_embeddings(embedding_id: str):
       return fetch_embeddings(embedding_id)
   ```
4. Review and optimize database indexes
5. Consider using Redis for caching search results
6. Scale application horizontally if needed

### Issue: High Memory Usage
**Symptoms**: Application memory consumption grows over time.

**Resolution Steps**:
1. Monitor memory usage with profiling tools
2. Check for memory leaks in embedding generation
3. Implement proper cleanup for temporary files:
   ```python
   import tempfile
   import os
   
   with tempfile.NamedTemporaryFile(delete=True) as temp_file:
       # Process file
       pass  # File automatically deleted
   ```
4. Configure garbage collection settings
5. Set appropriate memory limits for containers

## Deployment Issues

### Issue: Blue-Green Deployment Fails
**Symptoms**: Deployment script fails during traffic switching.

**Resolution Steps**:
1. Check deployment script logs for specific errors
2. Verify Kubernetes cluster connectivity:
   ```bash
   kubectl cluster-info
   ```
3. Ensure sufficient resources are available:
   ```bash
   kubectl top nodes
   kubectl describe nodes
   ```
4. Verify health check endpoints are responding:
   ```bash
   kubectl port-forward service/app-service 8080:80
   curl http://localhost:8080/health
   ```
5. Check service mesh configuration if applicable

### Issue: Rollback Operation Fails
**Symptoms**: Rollback script cannot switch traffic back to previous version.

**Resolution Steps**:
1. Verify previous deployment still exists:
   ```bash
   kubectl get deployments -n your-namespace
   ```
2. Check service selector configuration:
   ```bash
   kubectl describe service your-service -n your-namespace
   ```
3. Manually update service selector if needed:
   ```bash
   kubectl patch service your-service -n your-namespace -p \
     '{"spec":{"selector":{"version":"previous-version"}}}'
   ```
4. Verify network policies allow traffic to previous version

## Monitoring Issues

### Issue: Metrics Not Appearing in Grafana
**Symptoms**: Grafana dashboards show no data or missing metrics.

**Resolution Steps**:
1. Verify Prometheus is scraping metrics:
   ```bash
   curl http://prometheus:9090/api/v1/targets
   ```
2. Check Prometheus configuration for correct targets
3. Verify Grafana data source configuration:
   ```bash
   # In Grafana, go to Configuration  Data Sources
   # Test connection to Prometheus
   ```
4. Check application metrics endpoint:
   ```bash
   curl https://api.orianesearch.example.com/metrics
   ```
5. Review Prometheus and Grafana logs for errors

### Issue: Alerts Not Firing
**Symptoms**: Expected alerts are not being triggered despite metric thresholds being exceeded.

**Resolution Steps**:
1. Verify alert rules configuration in Prometheus
2. Check Alertmanager configuration and status:
   ```bash
   curl http://alertmanager:9093/api/v1/status
   ```
3. Test alert rule expressions in Prometheus UI
4. Verify notification channels (email, Slack, etc.) are configured correctly
5. Check alert rule evaluation interval and duration settings

## Recovery Procedures

### Database Recovery
1. **From Backup**:
   ```bash
   ./scripts/ops/rollback.sh --type database --backup-id 20240115_143000
   ```

2. **Point-in-Time Recovery**:
   - Use PostgreSQL WAL files for point-in-time recovery
   - Follow PostgreSQL documentation for PITR procedures

### Application Recovery
1. **Deployment Rollback**:
   ```bash
   ./scripts/ops/rollback.sh --type deployment --env production
   ```

2. **Service Restart**:
   ```bash
   kubectl rollout restart deployment/orianesearch-app
   ```

### Data Recovery
1. **S3 Data Recovery**:
   - Use S3 versioning to restore previous versions
   - Implement S3 backup and restoration procedures

2. **Vector Database Recovery**:
   - Restore from Qdrant snapshots
   - Re-generate embeddings if necessary

## Prevention Strategies

### Regular Maintenance
1. **Automated Backups**:
   ```bash
   # Schedule daily backups
   0 2 * * * /path/to/scripts/ops/backup.sh --env production
   ```

2. **Health Check Monitoring**:
   - Set up continuous health check monitoring
   - Configure alerts for service degradation

3. **Performance Testing**:
   - Regular load testing to identify bottlenecks
   - Performance regression testing with new releases

### Best Practices
1. **Error Handling**:
   - Implement comprehensive error handling in client applications
   - Use circuit breakers for external service calls

2. **Resource Management**:
   - Set appropriate resource limits and requests
   - Monitor resource usage trends

3. **Security**:
   - Regular security updates and patches
   - API key rotation procedures
   - Access control reviews

For additional support, check the system logs, metrics dashboards, and contact the development team with specific error messages and reproduction steps.
