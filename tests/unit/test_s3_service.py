import pytest
import io
from datetime import timedelta
from unittest.mock import patch, MagicMock
from botocore.exceptions import ClientError

from app.services.s3_service import (
    S3Service, 
    S3ServiceError, 
    UploadError, 
    URLGenerationError,
    ConfigurationError
)


class TestS3Service:
    """Test suite for S3Service."""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings for S3Service."""
        with patch('app.services.s3_service.settings') as mock:
            mock.AWS_ACCESS_KEY_ID = "test_key"
            mock.AWS_SECRET_ACCESS_KEY = "test_secret"
            mock.AWS_REGION = "us-east-1"
            yield mock
    
    @pytest.fixture
    def mock_boto_client(self):
        """Mock boto3 client."""
        with patch('app.services.s3_service.boto3.client') as mock:
            yield mock
    
    @pytest.fixture
    def s3_service(self, mock_settings, mock_boto_client):
        """Create S3Service instance with mocked dependencies."""
        mock_client = MagicMock()
        mock_boto_client.return_value = mock_client
        service = S3Service()
        service.s3_client = mock_client
        return service
    
    def test_s3_service_initialization_success(self, mock_settings, mock_boto_client):
        """Test successful S3Service initialization."""
        mock_client = MagicMock()
        mock_boto_client.return_value = mock_client
        
        service = S3Service()
        
        mock_boto_client.assert_called_once_with(
            's3',
            aws_access_key_id="test_key",
            aws_secret_access_key="test_secret",
            region_name="us-east-1"
        )
        assert service.s3_client == mock_client
    
    def test_s3_service_initialization_failure(self, mock_settings, mock_boto_client):
        """Test S3Service initialization failure."""
        mock_boto_client.side_effect = Exception("Connection failed")
        
        with pytest.raises(ConfigurationError, match="S3 client initialization failed"):
            S3Service()
    
    def test_upload_file_success(self, s3_service):
        """Test successful file upload."""
        file_bytes = b'test file content'
        bucket_name = 'test-bucket'
        object_name = 'test-object'
        
        result = s3_service.upload_file(file_bytes, bucket_name, object_name)
        
        assert result is True
        s3_service.s3_client.put_object.assert_called_once_with(
            Body=file_bytes, 
            Bucket=bucket_name, 
            Key=object_name
        )
    
    def test_upload_file_with_extra_args(self, s3_service):
        """Test file upload with extra arguments."""
        file_bytes = b'test file content'
        bucket_name = 'test-bucket'
        object_name = 'test-object'
        extra_args = {'ContentType': 'image/jpeg', 'Metadata': {'key': 'value'}}
        
        result = s3_service.upload_file(file_bytes, bucket_name, object_name, extra_args)
        
        assert result is True
        s3_service.s3_client.put_object.assert_called_once_with(
            Body=file_bytes, 
            Bucket=bucket_name, 
            Key=object_name,
            ContentType='image/jpeg',
            Metadata={'key': 'value'}
        )
    
    def test_upload_file_client_error(self, s3_service):
        """Test file upload with ClientError."""
        s3_service.s3_client.put_object.side_effect = ClientError(
            error_response={'Error': {'Message': 'Access denied'}},
            operation_name='PutObject'
        )
        
        with pytest.raises(UploadError):
            s3_service.upload_file(b'test', 'bucket', 'object')
    
    def test_upload_file_generic_error(self, s3_service):
        """Test file upload with generic error."""
        s3_service.s3_client.put_object.side_effect = Exception("Unexpected error")
        
        with pytest.raises(UploadError):
            s3_service.upload_file(b'test', 'bucket', 'object')
    
    def test_upload_file_with_metadata_success(self, s3_service):
        """Test successful file upload with metadata."""
        file_bytes = b'test content'
        bucket_name = 'test-bucket'
        object_name = 'test-object'
        metadata = {'key1': 'value1', 'key2': 'value2'}
        content_type = 'text/plain'
        
        result = s3_service.upload_file_with_metadata(
            file_bytes, bucket_name, object_name, metadata, content_type
        )
        
        assert result is True
        s3_service.s3_client.put_object.assert_called_once_with(
            Body=file_bytes,
            Bucket=bucket_name,
            Key=object_name,
            Metadata=metadata,
            ContentType=content_type
        )
    
    def test_download_file_success(self, s3_service):
        """Test successful file download."""
        expected_data = b'downloaded content'
        mock_response = {
            'Body': io.BytesIO(expected_data)
        }
        s3_service.s3_client.get_object.return_value = mock_response
        
        result = s3_service.download_file('bucket', 'object')
        
        assert result == expected_data
        s3_service.s3_client.get_object.assert_called_once_with(
            Bucket='bucket', 
            Key='object'
        )
    
    def test_download_file_client_error(self, s3_service):
        """Test file download with ClientError."""
        s3_service.s3_client.get_object.side_effect = ClientError(
            error_response={'Error': {'Message': 'Not found'}},
            operation_name='GetObject'
        )
        
        with pytest.raises(S3ServiceError, match="Download failed"):
            s3_service.download_file('bucket', 'object')
    
    def test_delete_file_success(self, s3_service):
        """Test successful file deletion."""
        result = s3_service.delete_file('bucket', 'object')
        
        assert result is True
        s3_service.s3_client.delete_object.assert_called_once_with(
            Bucket='bucket', 
            Key='object'
        )
    
    def test_delete_file_error(self, s3_service):
        """Test file deletion with error."""
        s3_service.s3_client.delete_object.side_effect = ClientError(
            error_response={'Error': {'Message': 'Access denied'}},
            operation_name='DeleteObject'
        )
        
        with pytest.raises(S3ServiceError, match="Deletion failed"):
            s3_service.delete_file('bucket', 'object')
    
    def test_file_exists_true(self, s3_service):
        """Test file exists check when file exists."""
        result = s3_service.file_exists('bucket', 'object')
        
        assert result is True
        s3_service.s3_client.head_object.assert_called_once_with(
            Bucket='bucket', 
            Key='object'
        )
    
    def test_file_exists_false(self, s3_service):
        """Test file exists check when file doesn't exist."""
        s3_service.s3_client.head_object.side_effect = ClientError(
            error_response={'Error': {'Code': '404'}},
            operation_name='HeadObject'
        )
        
        result = s3_service.file_exists('bucket', 'object')
        
        assert result is False
    
    def test_file_exists_other_error(self, s3_service):
        """Test file exists check with other errors."""
        s3_service.s3_client.head_object.side_effect = ClientError(
            error_response={'Error': {'Code': '403', 'Message': 'Access denied'}},
            operation_name='HeadObject'
        )
        
        with pytest.raises(S3ServiceError, match="File existence check failed"):
            s3_service.file_exists('bucket', 'object')
    
    def test_generate_signed_url_success(self, s3_service):
        """Test successful signed URL generation."""
        expected_url = 'https://bucket.s3.amazonaws.com/object?signature=xyz'
        s3_service.s3_client.generate_presigned_url.return_value = expected_url
        
        result = s3_service.generate_signed_url('bucket', 'object')
        
        assert result == expected_url
        s3_service.s3_client.generate_presigned_url.assert_called_once_with(
            'get_object',
            Params={'Bucket': 'bucket', 'Key': 'object'},
            ExpiresIn=900  # 15 minutes
        )
    
    def test_generate_signed_url_custom_expiration(self, s3_service):
        """Test signed URL generation with custom expiration."""
        expected_url = 'https://bucket.s3.amazonaws.com/object?signature=xyz'
        s3_service.s3_client.generate_presigned_url.return_value = expected_url
        expiration = timedelta(hours=1)
        
        result = s3_service.generate_signed_url('bucket', 'object', expiration)
        
        assert result == expected_url
        s3_service.s3_client.generate_presigned_url.assert_called_once_with(
            'get_object',
            Params={'Bucket': 'bucket', 'Key': 'object'},
            ExpiresIn=3600  # 1 hour
        )
    
    def test_generate_signed_url_error(self, s3_service):
        """Test signed URL generation with error."""
        s3_service.s3_client.generate_presigned_url.side_effect = ClientError(
            error_response={'Error': {'Message': 'Access denied'}},
            operation_name='GeneratePresignedUrl'
        )
        
        with pytest.raises(URLGenerationError):
            s3_service.generate_signed_url('bucket', 'object')
    
    def test_health_check_success(self, s3_service):
        """Test successful health check."""
        s3_service.s3_client.list_buckets.return_value = {'Buckets': []}
        
        result = s3_service.health_check()
        
        assert result['status'] == 'healthy'
        assert result['connected'] is True
        s3_service.s3_client.list_buckets.assert_called_once()
    
    def test_health_check_failure(self, s3_service):
        """Test health check with failure."""
        s3_service.s3_client.list_buckets.side_effect = Exception("Connection failed")
        
        result = s3_service.health_check()
        
        assert result['status'] == 'unhealthy'
        assert result['connected'] is False
        assert 'error' in result
    
    def test_close(self, s3_service):
        """Test closing service connection."""
        # Should not raise any exception
        s3_service.close()
        
    def test_singleton_get_s3_service(self, mock_settings, mock_boto_client):
        """Test singleton S3Service instance."""
        mock_client = MagicMock()
        mock_boto_client.return_value = mock_client
        
        # Clear any existing instance
        from app.services.s3_service import _s3_service_instance
        import app.services.s3_service as s3_module
        s3_module._s3_service_instance = None
        
        from app.services.s3_service import get_s3_service
        
        service1 = get_s3_service()
        service2 = get_s3_service()
        
        assert service1 is service2  # Same instance

