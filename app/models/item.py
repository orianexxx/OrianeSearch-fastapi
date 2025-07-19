"""
Item data models.
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class ItemBase(BaseModel):
    """Base item model."""
    name: str
    description: Optional[str] = None
    price: Optional[float] = None
    is_active: bool = True


class ItemCreate(ItemBase):
    """Model for creating items."""
    pass


class ItemUpdate(BaseModel):
    """Model for updating items."""
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_active: Optional[bool] = None


class Item(ItemBase):
    """Item model with database fields."""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        """Pydantic configuration."""
        orm_mode = True
