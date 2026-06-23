from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from database.models import Collection, CollectionVideo, Video
from database.repositories.base import BaseRepository


class CollectionRepository(BaseRepository[Collection]):
    def __init__(self, db: Session):
        super().__init__(Collection, db)

    def create_collection(
        self,
        user_id: uuid.UUID,
        name: str,
        description: Optional[str] = None,
    ) -> Collection:
        """Create a new collection folder for a user."""
        collection = Collection(
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
        )
        return self.create(collection)

    def get_by_user(self, user_id: uuid.UUID) -> List[Collection]:
        """Fetch all collections belonging to a specific user."""
        return (
            self.db.query(Collection)
            .filter(Collection.user_id == user_id)
            .order_by(Collection.created_at.desc())
            .all()
        )

    def add_video_to_collection(self, collection_id: uuid.UUID, video_id: uuid.UUID) -> bool:
        """Link a video to a collection. Avoids duplicate entries."""
        collection = self.db.query(Collection).filter(Collection.id == collection_id).first()
        video = self.db.query(Video).filter(Video.id == video_id).first()
        if not collection or not video:
            return False
        if video not in collection.videos:
            collection.videos.append(video)
            self.db.commit()
        return True

    def remove_video_from_collection(self, collection_id: uuid.UUID, video_id: uuid.UUID) -> bool:
        """Unlink a video from a collection."""
        collection = self.db.query(Collection).filter(Collection.id == collection_id).first()
        video = self.db.query(Video).filter(Video.id == video_id).first()
        if not collection or not video:
            return False
        if video in collection.videos:
            collection.videos.remove(video)
            self.db.commit()
            return True
        return False

