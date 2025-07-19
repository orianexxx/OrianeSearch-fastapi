"""
Item service for business logic.
"""
from typing import List, Optional
from datetime import datetime
from app.models.item import Item, ItemCreate, ItemUpdate
from app.core.logging import get_logger

logger = get_logger(__name__)


class ItemService:
    """Service class for item operations."""
    
    def __init__(self):
        """Initialize the service."""
        # In a real application, this would inject a repository or database session
        self._items_db = []  # Mock database
        self._next_id = 1
    
    async def get_items(self, skip: int = 0, limit: int = 100) -> List[Item]:
        """Get all items with pagination."""
        logger.info(f"Fetching items with skip={skip}, limit={limit}")
        return self._items_db[skip:skip + limit]
    
    async def get_item(self, item_id: int) -> Optional[Item]:
        """Get item by ID."""
        logger.info(f"Fetching item with id={item_id}")
        for item in self._items_db:
            if item.id == item_id:
                return item
        return None
    
    async def create_item(self, item_data: ItemCreate) -> Item:
        """Create a new item."""
        logger.info(f"Creating item: {item_data.name}")
        now = datetime.utcnow()
        
        new_item = Item(
            id=self._next_id,
            name=item_data.name,
            description=item_data.description,
            price=item_data.price,
            is_active=item_data.is_active,
            created_at=now,
            updated_at=now
        )
        
        self._items_db.append(new_item)
        self._next_id += 1
        
        logger.info(f"Created item with id={new_item.id}")
        return new_item
    
    async def update_item(self, item_id: int, item_data: ItemUpdate) -> Optional[Item]:
        """Update an existing item."""
        logger.info(f"Updating item with id={item_id}")
        
        for i, item in enumerate(self._items_db):
            if item.id == item_id:
                update_data = item_data.dict(exclude_unset=True)
                if update_data:
                    update_data['updated_at'] = datetime.utcnow()
                    updated_item = item.copy(update=update_data)
                    self._items_db[i] = updated_item
                    logger.info(f"Updated item with id={item_id}")
                    return updated_item
                return item
        
        logger.warning(f"Item with id={item_id} not found for update")
        return None
    
    async def delete_item(self, item_id: int) -> bool:
        """Delete an item."""
        logger.info(f"Deleting item with id={item_id}")
        
        for i, item in enumerate(self._items_db):
            if item.id == item_id:
                del self._items_db[i]
                logger.info(f"Deleted item with id={item_id}")
                return True
        
        logger.warning(f"Item with id={item_id} not found for deletion")
        return False
