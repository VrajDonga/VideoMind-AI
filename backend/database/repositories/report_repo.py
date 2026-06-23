from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from database.models import Report
from database.repositories.base import BaseRepository


class ReportRepository(BaseRepository[Report]):
    def __init__(self, db: Session):
        super().__init__(Report, db)

    def create_report(
        self,
        user_id: uuid.UUID,
        title: str,
        content: str,
        video_id: Optional[uuid.UUID] = None,
    ) -> Report:
        """Save a new structured summary or generated report."""
        report = Report(
            user_id=user_id,
            video_id=video_id,
            title=title.strip(),
            content=content.strip(),
        )
        return self.create(report)

    def get_by_user(self, user_id: uuid.UUID) -> List[Report]:
        """Fetch all reports belonging to a specific user, ordered from most recent to oldest."""
        return (
            self.db.query(Report)
            .filter(Report.user_id == user_id)
            .order_by(Report.created_at.desc())
            .all()
        )
