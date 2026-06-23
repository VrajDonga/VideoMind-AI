from database.repositories.base import BaseRepository
from database.repositories.user_repo import UserRepository
from database.repositories.otp_repo import OtpRepository
from database.repositories.video_repo import VideoRepository
from database.repositories.kb_repo import KnowledgeBaseRepository
from database.repositories.collection_repo import CollectionRepository
from database.repositories.history_repo import SearchHistoryRepository
from database.repositories.report_repo import ReportRepository
from database.repositories.analytics_repo import AnalyticsRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "OtpRepository",
    "VideoRepository",
    "KnowledgeBaseRepository",
    "CollectionRepository",
    "SearchHistoryRepository",
    "ReportRepository",
    "AnalyticsRepository",
]
