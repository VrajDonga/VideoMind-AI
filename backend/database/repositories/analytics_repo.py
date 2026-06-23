from typing import List
import uuid
from sqlalchemy.orm import Session
from database.models import Analytics
from database.repositories.base import BaseRepository


class AnalyticsRepository(BaseRepository[Analytics]):
    def __init__(self, db: Session):
        super().__init__(Analytics, db)

    def log_event(
        self,
        user_id: uuid.UUID,
        event_type: str,
        event_data: dict,
    ) -> Analytics:
        """Log a telemetry or audit trail event with JSON data payload."""
        event = Analytics(
            user_id=user_id,
            event_type=event_type.strip(),
            event_data=event_data,
        )
        return self.create(event)

    def get_by_user(self, user_id: uuid.UUID, limit: int = 100) -> List[Analytics]:
        """Retrieve recent events logged for a specific user."""
        return (
            self.db.query(Analytics)
            .filter(Analytics.user_id == user_id)
            .order_by(Analytics.created_at.desc())
            .limit(limit)
            .all()
        )
