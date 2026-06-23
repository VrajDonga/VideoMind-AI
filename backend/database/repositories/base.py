from typing import Type, TypeVar, Generic, List, Optional
from sqlalchemy.orm import Session
import uuid
from database.config import Base

T = TypeVar('T', bound=Base)

class BaseRepository(Generic[T]):
    def __init__(self, model: Type[T], db: Session):
        self.model = model
        self.db = db

    def get_by_id(self, id: uuid.UUID) -> Optional[T]:
        """Fetch a single record by ID."""
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """Fetch all records with offset and limit."""
        return self.db.query(self.model).offset(skip).limit(limit).all()

    def create(self, obj: T) -> T:
        """Create and commit a database record."""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self) -> None:
        """Commit changes to the database."""
        self.db.commit()

    def delete(self, obj: T) -> None:
        """Delete and commit a database record."""
        self.db.delete(obj)
        self.db.commit()
