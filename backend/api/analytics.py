import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date
from database.config import get_db
from database.models import User, Video, VideoChunk, Collection
from api.video import get_current_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("")
async def get_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print(f"[LOG] Analytics Queries executed: fetching analytics for user {current_user.id}", flush=True)
    logger.info(f"Analytics request received for user {current_user.id}")
    
    total_videos = db.query(Video).filter(Video.user_id == current_user.id).count()
    print(f"Videos counted: {total_videos}", flush=True)
    logger.info(f"Videos counted: {total_videos}")
    
    total_chunks = (
        db.query(VideoChunk)
        .join(Video, Video.id == VideoChunk.video_id)
        .filter(Video.user_id == current_user.id)
        .count()
    )
    print(f"Chunks counted: {total_chunks}", flush=True)
    logger.info(f"Chunks counted: {total_chunks}")
    
    transcript_characters = (
        db.query(func.sum(func.length(Video.transcript)))
        .filter(Video.user_id == current_user.id)
        .filter(Video.transcript.isnot(None))
        .scalar()
    ) or 0
    
    completed_videos = (
        db.query(Video)
        .filter(Video.user_id == current_user.id)
        .filter(Video.status == "completed")
        .count()
    )
    
    success_rate = (completed_videos / total_videos * 100) if total_videos > 0 else 0
    print(f"Success rate calculated: {success_rate}", flush=True)
    logger.info(f"Success rate calculated: {success_rate}")
    
    # Channel distribution
    channel_data = (
        db.query(Video.channel_name, func.count(Video.id))
        .filter(Video.user_id == current_user.id)
        .group_by(Video.channel_name)
        .order_by(func.count(Video.id).desc())
        .all()
    )
    channels = [{"channel_name": row[0] or "Unknown Channel", "count": row[1]} for row in channel_data]
    
    # Recent activity
    recent_videos = (
        db.query(Video)
        .filter(Video.user_id == current_user.id)
        .order_by(Video.created_at.desc())
        .limit(10)
        .all()
    )
    recent_activity = [{
        "title": v.title or "Untitled Video",
        "status": v.status,
        "created_at": v.created_at.isoformat() if v.created_at else None
    } for v in recent_videos]
    
    # Videos processed per day
    daily_data = (
        db.query(cast(Video.created_at, Date).label("day"), func.count(Video.id))
        .filter(Video.user_id == current_user.id)
        .group_by(cast(Video.created_at, Date))
        .order_by(cast(Video.created_at, Date))
        .all()
    )
    videos_per_day = [{"date": row[0].isoformat() if row[0] else "Unknown", "count": row[1]} for row in daily_data]
    
    # Collection statistics
    collections = db.query(Collection).filter(Collection.user_id == current_user.id).all()
    total_collections = len(collections)
    col_counts = [len(c.videos) for c in collections]
    avg_videos = (sum(col_counts) / total_collections) if total_collections > 0 else 0.0
    collection_list = [{
        "id": str(c.id),
        "name": c.name,
        "video_count": len(c.videos)
    } for c in collections]
    
    collection_stats = {
        "total_collections": total_collections,
        "avg_videos": avg_videos,
        "collections": collection_list
    }
    
    print("Analytics response sent", flush=True)
    logger.info("Analytics response sent")
    
    return {
        "total_videos": total_videos,
        "total_chunks": total_chunks,
        "transcript_characters": transcript_characters,
        "success_rate": success_rate,
        "channels": channels,
        "recent_activity": recent_activity,
        "videos_per_day": videos_per_day,
        "collection_stats": collection_stats
    }
