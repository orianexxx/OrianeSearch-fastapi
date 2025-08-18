"""
Item models for the application.
"""
from typing import Optional
from pydantic import BaseModel


class ItemBase(BaseModel):
    """Base item model."""
    title: str
    description: Optional[str] = None


class ItemCreate(ItemBase):
    """Item creation model."""
    pass


class ItemUpdate(ItemBase):
    """Item update model."""
    title: Optional[str] = None


class ItemInDBBase(ItemBase):
    """Base item model with ID."""
    id: int

    class Config:
        from_attributes = True


class Item(ItemInDBBase):
    """Item model for API responses."""
    pass


class ItemInDB(ItemInDBBase):
    """Item model for database operations."""
    pass
