import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from database.config import get_db
from database.models import User, Collection, Video
from database.repositories.collection_repo import CollectionRepository
from api.video import get_current_user_from_token

router = APIRouter(prefix="/api/collections", tags=["collections"])

class CollectionCreateUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

class VideoCollectionAssociation(BaseModel):
    video_id: uuid.UUID

@router.post("")
async def create_collection(
    payload: CollectionCreateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Collection name cannot be empty."
        )
        
    # Prevent duplicate collection names per user
    existing = db.query(Collection).filter(Collection.user_id == current_user.id, Collection.name == name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Collection with this name already exists."
        )
        
    repo = CollectionRepository(db)
    collection = repo.create_collection(
        user_id=current_user.id,
        name=name,
        description=payload.description
    )
    print(f"[LOG] Collection Updates: create: collection_id={collection.id}, name={collection.name}", flush=True)
    return {
        "id": str(collection.id),
        "name": collection.name,
        "description": collection.description,
        "created_at": collection.created_at.isoformat() if collection.created_at else None,
        "video_count": 0
    }

@router.get("")
async def list_collections(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    repo = CollectionRepository(db)
    collections = repo.get_by_user(current_user.id)
    
    result = []
    for c in collections:
        result.append({
            "id": str(c.id),
            "name": c.name,
            "description": c.description,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "video_count": len(c.videos)
        })
    return result

@router.get("/{collection_id}")
async def get_collection(
    collection_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    repo = CollectionRepository(db)
    collection = repo.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Collection not found."
        )
        
    videos_list = []
    for v in collection.videos:
        videos_list.append({
            "id": str(v.id),
            "title": v.title,
            "channel_name": v.channel_name,
            "thumbnail": v.thumbnail,
            "status": v.status,
            "duration": v.duration,
            "url": v.url
        })
        
    return {
        "id": str(collection.id),
        "name": collection.name,
        "description": collection.description,
        "created_at": collection.created_at.isoformat() if collection.created_at else None,
        "videos": videos_list
    }

@router.put("/{collection_id}")
async def update_collection(
    collection_id: uuid.UUID,
    payload: CollectionCreateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    repo = CollectionRepository(db)
    collection = repo.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Collection not found."
        )
        
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Collection name cannot be empty."
        )
        
    # Prevent duplicate name
    existing = db.query(Collection).filter(
        Collection.user_id == current_user.id,
        Collection.name == name,
        Collection.id != collection_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Collection with this name already exists."
        )
        
    collection.name = name
    if payload.description is not None:
        collection.description = payload.description.strip()
        
    repo.update()
    print(f"[LOG] Collection Updates: update: collection_id={collection.id}, name={collection.name}", flush=True)
    
    return {
        "id": str(collection.id),
        "name": collection.name,
        "description": collection.description,
        "created_at": collection.created_at.isoformat() if collection.created_at else None,
        "video_count": len(collection.videos)
    }

@router.delete("/{collection_id}")
async def delete_collection(
    collection_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    repo = CollectionRepository(db)
    collection = repo.get_by_id(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Collection not found."
        )
        
    repo.delete(collection)
    print(f"[LOG] Collection Updates: delete: collection_id={collection_id}", flush=True)
    return {"success": True, "message": "Collection successfully deleted."}

# Endpoints to Add/Remove videos
@router.post("/{collection_id}/videos")
async def add_video_to_collection_endpoint(
    collection_id: uuid.UUID,
    payload: VideoCollectionAssociation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    # Check collection ownership
    collection = db.query(Collection).filter(Collection.id == collection_id, Collection.user_id == current_user.id).first()
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Collection not found."
        )
        
    # Check video ownership
    video = db.query(Video).filter(Video.id == payload.video_id, Video.user_id == current_user.id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found."
        )
        
    repo = CollectionRepository(db)
    repo.add_video_to_collection(collection_id, payload.video_id)
    print(f"[LOG] Collection Updates: add_video: collection_id={collection_id}, video_id={payload.video_id}", flush=True)
    return {"success": True, "message": "Video successfully added to collection."}

@router.delete("/{collection_id}/videos/{video_id}")
async def remove_video_from_collection_endpoint(
    collection_id: uuid.UUID,
    video_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    # Check collection ownership
    collection = db.query(Collection).filter(Collection.id == collection_id, Collection.user_id == current_user.id).first()
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Collection not found."
        )
        
    repo = CollectionRepository(db)
    removed = repo.remove_video_from_collection(collection_id, video_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video is not in this collection."
        )
    print(f"[LOG] Collection Updates: remove_video: collection_id={collection_id}, video_id={video_id}", flush=True)
    return {"success": True, "message": "Video successfully removed from collection."}

class MoveVideoRequest(BaseModel):
    video_id: uuid.UUID
    source_collection_id: uuid.UUID
    target_collection_id: uuid.UUID

@router.post("/move-video")
async def move_video(
    payload: MoveVideoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    # Verify ownership of source collection
    source = db.query(Collection).filter(Collection.id == payload.source_collection_id, Collection.user_id == current_user.id).first()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source collection not found."
        )
        
    # Verify ownership of target collection
    target = db.query(Collection).filter(Collection.id == payload.target_collection_id, Collection.user_id == current_user.id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target collection not found."
        )
        
    repo = CollectionRepository(db)
    # Remove from source
    removed = repo.remove_video_from_collection(payload.source_collection_id, payload.video_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video is not in the source collection."
        )
        
    # Add to target
    repo.add_video_to_collection(payload.target_collection_id, payload.video_id)
    
    print(f"[LOG] Collection Updates: move_video: video_id={payload.video_id}, source={payload.source_collection_id}, target={payload.target_collection_id}", flush=True)
    
    return {"success": True, "message": "Video successfully moved."}
