"""
AWS S3 Service

Provides operations for uploading, downloading, and managing objects in AWS S3.
Enhancements include better error handling and a signed-URL helper.
"""

import logging
import boto3
from fastapi import HTTPException
from botocore.exceptions import ClientError
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class S3ServiceError(Exception):
    """Base exception for S3Service."""
    pass


class UploadError(S3ServiceError):
    """Exception raised for upload failures."""
    pass


class URLGenerationError(S3ServiceError):
    """Exception raised for signed URL generation failures."""
    pass


class ConfigurationError(S3ServiceError):
    """Exception raised when service is misconfigured."""
    pass


class S3Service:
    """Enhanced S3 Service with improved error handling and signed URL support."""
    
    def __init__(self):
        """Initialize S3 client."""
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            logger.info("S3Service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize S3Service: {e}")
            raise ConfigurationError("S3 client initialization failed")

    def upload_file(self, file_bytes: bytes, bucket_name: str, object_name: str, 
                    extra_args: Optional[Dict[str, Any]] = None) -> bool:
        """Upload file bytes to S3.

        Args:
            file_bytes: Bytes of the file to upload.
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
            extra_args: Extra arguments for S3 put_object call.
        
        Returns:
            True if upload was successful, False otherwise.

        Raises:
            UploadError: If upload fails.
        """
        try:
            logger.debug(f"Uploading to s3://{bucket_name}/{object_name}")
            self.s3_client.put_object(Body=file_bytes, Bucket=bucket_name, Key=object_name, **(extra_args or {}))
            logger.info(f"Upload to s3://{bucket_name}/{object_name} successful")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload to S3: {e.response['Error']['Message']}")
            raise UploadError(e)
        except Exception as e:
            logger.error(f"Unexpected error during upload to S3: {e}")
            raise UploadError(e)
    
    def upload_file_with_metadata(self, 
                                file_bytes: bytes, 
                                bucket_name: str, 
                                object_name: str,
                                metadata: Optional[Dict[str, str]] = None,
                                content_type: Optional[str] = None) -> bool:
        """Upload file bytes to S3 with metadata.

        Args:
            file_bytes: Bytes of the file to upload.
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
            metadata: Metadata dictionary to attach to the object.
            content_type: Content type of the file.
        
        Returns:
            True if upload was successful, False otherwise.

        Raises:
            UploadError: If upload fails.
        """
        try:
            extra_args = {}
            if metadata:
                extra_args['Metadata'] = metadata
            if content_type:
                extra_args['ContentType'] = content_type
            
            return self.upload_file(file_bytes, bucket_name, object_name, extra_args)
        except Exception as e:
            logger.error(f"Failed to upload file with metadata: {e}")
            raise UploadError(e)
    
    def download_file(self, bucket_name: str, object_name: str) -> bytes:
        """Download file bytes from S3.

        Args:
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
        
        Returns:
            File contents as bytes.

        Raises:
            S3ServiceError: If download fails.
        """
        try:
            logger.debug(f"Downloading from s3://{bucket_name}/{object_name}")
            response = self.s3_client.get_object(Bucket=bucket_name, Key=object_name)
            data = response['Body'].read()
            logger.info(f"Download from s3://{bucket_name}/{object_name} successful")
            return data
        except ClientError as e:
            logger.error(f"Failed to download from S3: {e.response['Error']['Message']}")
            raise S3ServiceError(f"Download failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during download from S3: {e}")
            raise S3ServiceError(f"Download failed: {e}")
    
    def delete_file(self, bucket_name: str, object_name: str) -> bool:
        """Delete file from S3.

        Args:
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
        
        Returns:
            True if deletion was successful, False otherwise.

        Raises:
            S3ServiceError: If deletion fails.
        """
        try:
            logger.debug(f"Deleting s3://{bucket_name}/{object_name}")
            self.s3_client.delete_object(Bucket=bucket_name, Key=object_name)
            logger.info(f"Deletion of s3://{bucket_name}/{object_name} successful")
            return True
        except ClientError as e:
            logger.error(f"Failed to delete from S3: {e.response['Error']['Message']}")
            raise S3ServiceError(f"Deletion failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during deletion from S3: {e}")
            raise S3ServiceError(f"Deletion failed: {e}")
    
    def file_exists(self, bucket_name: str, object_name: str) -> bool:
        """Check if file exists in S3.

        Args:
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
        
        Returns:
            True if file exists, False otherwise.
        """
        try:
            self.s3_client.head_object(Bucket=bucket_name, Key=object_name)
            logger.debug(f"File s3://{bucket_name}/{object_name} exists")
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.debug(f"File s3://{bucket_name}/{object_name} does not exist")
                return False
            logger.error(f"Error checking file existence: {e.response['Error']['Message']}")
            raise S3ServiceError(f"File existence check failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during file existence check: {e}")
            raise S3ServiceError(f"File existence check failed: {e}")

    def generate_signed_url(self, bucket_name: str, object_name: str, 
                            expiration: timedelta = timedelta(minutes=15)) -> str:
        """Generate a presigned URL for an S3 object.

        Args:
            bucket_name: Name of the S3 bucket.
            object_name: S3 object name.
            expiration: Time period for which the presigned URL is valid.

        Returns:
            Presigned URL as a string.

        Raises:
            URLGenerationError: If URL generation fails.
        """
        try:
            logger.debug(f"Generating presigned URL for s3://{bucket_name}/{object_name}")
            response = self.s3_client.generate_presigned_url('get_object',
                                                             Params={'Bucket': bucket_name, 'Key': object_name},
                                                             ExpiresIn=int(expiration.total_seconds()))
            logger.info(f"Presigned URL generated for s3://{bucket_name}/{object_name}")
            return response
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e.response['Error']['Message']}")
            raise URLGenerationError(e)
        except Exception as e:
            logger.error(f"Unexpected error during URL generation: {e}")
            raise URLGenerationError(e)

    def health_check(self) -> Dict[str, Any]:
        """Perform a health check on S3 service.

        Returns:
            Health status as a dictionary.
        """
        try:
            # Attempt to list buckets as health check
            self.s3_client.list_buckets()
            logger.info("S3Service health check passed")
            return {
                "status": "healthy",
                "connected": True
            }
        except Exception as e:
            logger.error(f"S3Service health check failed: {e}")
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e)
            }

    def close(self):
        """Close the S3 client connection if needed."""
        # Boto3 clients typically don't need explicit closure
        logger.info("S3Service connection closed")


# Singleton instance
_s3_service_instance: Optional[S3Service] = None


def get_s3_service() -> S3Service:
    """Get or create a singleton S3Service instance."""
    global _s3_service_instance

    if _s3_service_instance is None:
        _s3_service_instance = S3Service()

    return _s3_service_instance

