"""
Sample items endpoints.
"""
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from app.models.item import Item, ItemCreate, ItemUpdate
from app.services.item_service import ItemService

router = APIRouter()


def get_item_service() -> ItemService:
    """Dependency to get item service."""
    return ItemService()


@router.get("/", response_model=List[Item])
async def get_items(
    skip: int = 0,
    limit: int = 100,
    service: ItemService = Depends(get_item_service)
):
    """Get all items."""
    return await service.get_items(skip=skip, limit=limit)


@router.get("/{item_id}", response_model=Item)
async def get_item(
    item_id: int,
    service: ItemService = Depends(get_item_service)
):
    """Get item by ID."""
    item = await service.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.post("/", response_model=Item)
async def create_item(
    item_data: ItemCreate,
    service: ItemService = Depends(get_item_service)
):
    """Create a new item."""
    return await service.create_item(item_data)


@router.put("/{item_id}", response_model=Item)
async def update_item(
    item_id: int,
    item_data: ItemUpdate,
    service: ItemService = Depends(get_item_service)
):
    """Update an existing item."""
    item = await service.update_item(item_id, item_data)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.delete("/{item_id}")
async def delete_item(
    item_id: int,
    service: ItemService = Depends(get_item_service)
):
    """Delete an item."""
    success = await service.delete_item(item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted successfully"}
