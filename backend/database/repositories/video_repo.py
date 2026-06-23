from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from database.models import Video, VideoChunk
from database.repositories.base import BaseRepository


from services.youtube_service import extract_video_id

class VideoRepository(BaseRepository[Video]):
    def __init__(self, db: Session):
        super().__init__(Video, db)

    def create_video(
        self,
        user_id: uuid.UUID,
        url: str,
        title: Optional[str] = None,
        duration: Optional[int] = None,
        channel_name: Optional[str] = None,
        thumbnail: Optional[str] = None,
        published_date: Optional[str] = None,
        description: Optional[str] = None,
        transcript: Optional[str] = None,
        status: str = "processing",
    ) -> Video:
        """Create a new video processing record."""
        video = Video(
            user_id=user_id,
            url=url.strip(),
            title=title.strip() if title else None,
            duration=duration,
            channel_name=channel_name.strip() if channel_name else None,
            thumbnail=thumbnail.strip() if thumbnail else None,
            published_date=published_date.strip() if published_date else None,
            description=description.strip() if description else None,
            transcript=transcript,
            status=status,
        )
        return self.create(video)

    def get_by_user_and_url(self, user_id: uuid.UUID, url: str) -> Optional[Video]:
        """Fetch a specific video by user and URL (matching the YouTube video ID)."""
        video_id = extract_video_id(url)
        if not video_id:
            return None
        
        user_videos = self.get_by_user(user_id)
        for video in user_videos:
            if extract_video_id(video.url) == video_id:
                return video
        return None

    def get_by_user(self, user_id: uuid.UUID) -> List[Video]:
        """Fetch all videos belonging to a specific user, ordered by creation time."""
        return (
            self.db.query(Video)
            .filter(Video.user_id == user_id)
            .order_by(Video.created_at.desc())
            .all()
        )

    def update_status(
        self,
        video_id: uuid.UUID,
        status: str,
        title: Optional[str] = None,
        duration: Optional[int] = None,
        transcript: Optional[str] = None,
        summary: Optional[str] = None,
    ) -> Optional[Video]:
        """Update the processing status, transcript, and summary of a video."""
        video = self.get_by_id(video_id)
        if not video:
            return None

        video.status = status
        if title is not None:
            video.title = title
        if duration is not None:
            video.duration = duration
        if transcript is not None:
            video.transcript = transcript
        if summary is not None:
            video.summary = summary

        self.update()
        return video

    def add_video_chunks(
        self,
        video_id: uuid.UUID,
        chunks: List[dict],
    ) -> List[VideoChunk]:
        """
        Bulk insert video segments/transcript chunks for search & future RAG capabilities.
        Each chunk is a dict containing: chunk_text, chunk_index, start_time, end_time, and optional embedding list.
        """
        db_chunks = []
        for ch in chunks:
            chunk = VideoChunk(
                video_id=video_id,
                chunk_text=ch["chunk_text"],
                chunk_index=ch["chunk_index"],
                start_time=ch.get("start_time"),
                end_time=ch.get("end_time"),
                embedding=ch.get("embedding"),
            )
            self.db.add(chunk)
            db_chunks.append(chunk)
        
        self.db.commit()
        return db_chunks
