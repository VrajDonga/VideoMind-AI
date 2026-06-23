import logging
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.config import get_db
from database.models import User, Video
from api.video import get_current_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/history", tags=["history"])

@router.get("")
async def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print("History request received", flush=True)
    logger.info("History request received")
    
    videos = (
        db.query(Video)
        .filter(Video.user_id == current_user.id)
        .order_by(Video.created_at.desc())
        .all()
    )
    
    print(f"Videos fetched: {len(videos)}", flush=True)
    logger.info(f"Videos fetched: {len(videos)}")
    
    response_data = []
    for video in videos:
        response_data.append({
            "id": str(video.id),
            "title": video.title,
            "channel_name": video.channel_name,
            "thumbnail": video.thumbnail,
            "status": video.status,
            "created_at": video.created_at.isoformat() if video.created_at else None,
            "published_date": video.published_date,
            "duration": video.duration,
            "url": video.url
        })
    return response_data

@router.delete("/{video_id}")
async def delete_history_item(
    video_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print(f"Video deleted: {video_id}", flush=True)
    logger.info(f"Video deleted: {video_id}")
    
    video = db.query(Video).filter(Video.id == video_id, Video.user_id == current_user.id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found or access denied."
        )
        
    try:
        db.delete(video)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete video {video_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error during deletion: {str(e)}"
        )
        
    try:
        from vector_store.vector_store import VectorStoreManager
        VectorStoreManager.remove_video_vectors(str(video_id))
    except Exception as e:
        logger.error(f"Failed to remove vector embeddings for video {video_id}: {e}", exc_info=True)
        
    print("History refreshed", flush=True)
    logger.info("History refreshed")
    return {"success": True, "message": "Video successfully deleted."}
