"""
Background tasks using Celery.
"""

from app.core.celery_app import celery_app

# Import task modules to register them with Celery
from . import video
from . import embeddings  
from . import batch
from . import general

__all__ = ['video', 'embeddings', 'batch', 'general']
