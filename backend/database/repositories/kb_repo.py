from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from database.models import KnowledgeBase, KnowledgeBaseVideo, Video
from database.repositories.base import BaseRepository


class KnowledgeBaseRepository(BaseRepository[KnowledgeBase]):
    def __init__(self, db: Session):
        super().__init__(KnowledgeBase, db)

    def create_kb(
        self,
        user_id: uuid.UUID,
        name: str,
        description: Optional[str] = None,
    ) -> KnowledgeBase:
        """Create a new knowledge base directory for a user."""
        kb = KnowledgeBase(
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
        )
        return self.create(kb)

    def get_by_user(self, user_id: uuid.UUID) -> List[KnowledgeBase]:
        """Fetch all knowledge bases belonging to a specific user."""
        return (
            self.db.query(KnowledgeBase)
            .filter(KnowledgeBase.user_id == user_id)
            .order_by(KnowledgeBase.created_at.desc())
            .all()
        )

    def add_video_to_kb(self, kb_id: uuid.UUID, video_id: uuid.UUID) -> bool:
        """Link a video to a knowledge base. Avoids duplicate entries."""
        exists = (
            self.db.query(KnowledgeBaseVideo)
            .filter(
                KnowledgeBaseVideo.knowledge_base_id == kb_id,
                KnowledgeBaseVideo.video_id == video_id,
            )
            .first()
        )
        if exists:
            return True

        association = KnowledgeBaseVideo(
            knowledge_base_id=kb_id,
            video_id=video_id,
        )
        self.db.add(association)
        self.db.commit()
        return True

    def remove_video_from_kb(self, kb_id: uuid.UUID, video_id: uuid.UUID) -> bool:
        """Unlink a video from a knowledge base."""
        association = (
            self.db.query(KnowledgeBaseVideo)
            .filter(
                KnowledgeBaseVideo.knowledge_base_id == kb_id,
                KnowledgeBaseVideo.video_id == video_id,
            )
            .first()
        )
        if not association:
            return False

        self.db.delete(association)
        self.db.commit()
        return True
