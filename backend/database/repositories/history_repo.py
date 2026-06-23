from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from database.models import SearchHistory
from database.repositories.base import BaseRepository


class SearchHistoryRepository(BaseRepository[SearchHistory]):
    def __init__(self, db: Session):
        super().__init__(SearchHistory, db)

    def log_search(
        self,
        user_id: uuid.UUID,
        query: str,
        response: str,
        video_id: Optional[uuid.UUID] = None,
    ) -> SearchHistory:
        """Log a new assistant query-response pair or global search event."""
        history = SearchHistory(
            user_id=user_id,
            video_id=video_id,
            query=query.strip(),
            response=response.strip(),
        )
        return self.create(history)

    def get_by_user(self, user_id: uuid.UUID, limit: int = 100) -> List[SearchHistory]:
        """Fetch search history log entries for a user, ordered from most recent to oldest."""
        return (
            self.db.query(SearchHistory)
            .filter(SearchHistory.user_id == user_id)
            .order_by(SearchHistory.created_at.desc())
            .limit(limit)
            .all()
        )
