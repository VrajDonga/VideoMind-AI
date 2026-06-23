import json
import logging
import uuid
import httpx
from fastapi import APIRouter, HTTPException, status, Depends, Header
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from database.config import get_db
from database.repositories.video_repo import VideoRepository
from database.repositories.user_repo import UserRepository
from api.models import ProcessVideoRequest, ChatRequest, CompareVideosRequest
from services.youtube_service import fetch_youtube_metadata, extract_video_id, fetch_youtube_transcript
from services.summary_service import generate_video_summary
from utils.security import verify_session_token
from database.models import User, Video, Report

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/video", tags=["video"])

def get_current_user_from_token(authorization: str | None = Header(None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication credentials."
        )
    token = authorization.split(" ")[1]
    email = verify_session_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or is invalid. Please log in again."
        )
    user_repo = UserRepository(db)
    user = user_repo.get_by_email(email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found."
        )
    return user

def validate_video_completed(video, db: Session) -> bool:
    if not video.transcript or not video.transcript.strip():
        return False
    if not video.summary or not video.summary.strip():
        return False
    try:
        s_data = json.loads(video.summary)
        if not isinstance(s_data, dict) or not s_data.get("quick") or not s_data.get("detailed") or not s_data.get("executive"):
            return False
    except Exception:
        return False
        
    from database.models import VideoChunk
    chunks = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).all()
    if not chunks:
        return False
    for chunk in chunks:
        if not chunk.embedding or len(chunk.embedding) == 0:
            return False
    return True

async def self_heal_video_if_needed(video, db: Session):
    """
    Ensures that if a video transcript exists (or can be extracted), its summary, chunks,
    FAISS vectors, and status are complete. Automatically repairs broken videos on the fly.
    """
    updated = False
    
    # 1. Self-heal Transcript (Auto-extraction/Reprocessing)
    if not video.transcript or not video.transcript.strip():
        print(f"[LOG] Self-heal: Transcript missing for video {video.id}. Attempting auto-extraction...", flush=True)
        logger.info(f"Self-heal: Transcript missing for video {video.id}. Attempting auto-extraction...")
        try:
            video_id = extract_video_id(video.url)
            if video_id:
                transcript = await run_in_threadpool(fetch_youtube_transcript, video_id)
                if transcript and transcript.strip():
                    video.transcript = transcript
                    updated = True
                else:
                    raise ValueError("Extracted transcript is empty.")
            else:
                raise ValueError("Could not extract video ID from URL.")
        except Exception as e:
            logger.error(f"Self-heal transcript extraction failed for video {video.id}: {e}", exc_info=True)
            if "limit reached" in str(e):
                video.summary = "Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            else:
                video.summary = f"Transcript extraction failed: {str(e)}"
            if video.status != "failed":
                video.status = "failed"
                updated = True
            db.commit()
            return

    # 2. Self-heal Summary
    need_summary = False
    if not video.summary or not video.summary.strip():
        need_summary = True
    else:
        try:
            s_data = json.loads(video.summary)
            if not isinstance(s_data, dict) or not s_data.get("quick") or not s_data.get("detailed") or not s_data.get("executive"):
                need_summary = True
        except Exception:
            need_summary = True
            
    if need_summary:
        print(f"[LOG] Self-heal: Generating missing summary for video {video.id}...", flush=True)
        logger.info(f"Self-heal: Generating missing summary for video {video.id}")
        try:
            summary_data = await run_in_threadpool(generate_video_summary, video.transcript)
            video.summary = json.dumps(summary_data)
            updated = True
        except Exception as e:
            logger.error(f"Self-heal summary generation failed: {e}", exc_info=True)
            if "limit reached" in str(e):
                video.summary = "Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            else:
                video.summary = f"Summary generation failed: {str(e)}"
            if video.status != "failed":
                video.status = "failed"
                updated = True

    # 3. Self-heal Chunks & Vectors
    from database.models import VideoChunk
    chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).count()
    if chunk_count == 0:
        print(f"[LOG] Self-heal: Chunks missing for video {video.id}. Generating on the fly...", flush=True)
        logger.info(f"Self-heal: Chunks missing for video {video.id}. Generating on the fly...")
        from services.chunking_service import chunk_transcript
        from services.embedding_service import generate_embeddings
        from vector_store.vector_store import VectorStoreManager
        
        try:
            chunks_data = chunk_transcript(video.transcript)
            if chunks_data:
                chunk_texts = [c["chunk_text"] for c in chunks_data]
                embeddings = await run_in_threadpool(generate_embeddings, chunk_texts)
                for idx, c in enumerate(chunks_data):
                    c["embedding"] = embeddings[idx]
                
                # Clear old relation
                from vector_store.vector_store import VectorStoreManager
                VectorStoreManager.remove_video_vectors(str(video.id))
                video.chunks = []
                db.flush()
                
                # Save chunks
                from database.repositories.video_repo import VideoRepository
                video_repo = VideoRepository(db)
                video_repo.add_video_chunks(video.id, chunks_data)
                
                metadata_list = [{"video_id": str(video.id), "chunk_index": c["chunk_index"]} for c in chunks_data]
                VectorStoreManager.add_vectors(embeddings, metadata_list)
                updated = True
        except Exception as e:
            logger.error(f"Self-heal chunking or embedding failed: {e}", exc_info=True)
            if "limit reached" in str(e):
                video.summary = "Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            else:
                video.summary = f"Embedding generation failed: {str(e)}"
            if video.status != "failed":
                video.status = "failed"
                updated = True

    # 4. Validate and Update status
    if validate_video_completed(video, db):
        if video.status != "completed":
            video.status = "completed"
            updated = True
    else:
        if video.status != "failed":
            video.status = "failed"
            updated = True

    if updated:
        db.commit()
        db.refresh(video)

@router.post("/process")
async def process_video(payload: ProcessVideoRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    print(f"[LOG] Analyze request received: URL={payload.url}, Reprocess={payload.reprocess}", flush=True)
    logger.info(f"Analyze request received: URL={payload.url}, Reprocess={payload.reprocess}")
    
    url = payload.url.strip()
    reprocess = payload.reprocess
    
    # 1. Validate YouTube URL
    video_id = extract_video_id(url)
    if not video_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid YouTube link."
        )
    
    # Canonicalize URL format
    url = f"https://www.youtube.com/watch?v={video_id}"
    video_repo = VideoRepository(db)
    
    # 2. Check for duplicate processing
    existing_video = video_repo.get_by_user_and_url(current_user.id, url)
    if existing_video and not reprocess:
        from datetime import datetime, timezone
        existing_video.url = url
        existing_video.created_at = datetime.now(timezone.utc)
        db.commit()
        # Self-heal on the fly: if completed but missing chunks, generate them
        from database.models import VideoChunk
        chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == existing_video.id).count()
        if existing_video.status == "completed" and chunk_count == 0 and existing_video.transcript:
            print(f"[LOG] Duplicate check: Video is completed but missing chunks. Auto-populating chunks...", flush=True)
            logger.info("Duplicate check: Video is completed but missing chunks. Auto-populating chunks...")
            
            from services.chunking_service import chunk_transcript
            from services.embedding_service import generate_embeddings
            from vector_store.vector_store import VectorStoreManager
            
            chunks_data = chunk_transcript(existing_video.transcript)
            if chunks_data:
                chunk_texts = [c["chunk_text"] for c in chunks_data]
                embeddings = await run_in_threadpool(generate_embeddings, chunk_texts)
                for idx, c in enumerate(chunks_data):
                    c["embedding"] = embeddings[idx]
                
                # Clear old chunks relation
                from vector_store.vector_store import VectorStoreManager
                VectorStoreManager.remove_video_vectors(str(existing_video.id))
                existing_video.chunks = []
                db.flush()
                
                video_repo.add_video_chunks(existing_video.id, chunks_data)
                
                metadata_list = [{"video_id": str(existing_video.id), "chunk_index": c["chunk_index"]} for c in chunks_data]
                VectorStoreManager.add_vectors(embeddings, metadata_list)
                print(f"[LOG] Successfully populated chunks for duplicate request.", flush=True)
                db.refresh(existing_video)

        print(f"[LOG] Duplicate processing requested for existing video (ID={existing_video.id}, status={existing_video.status}). Returning record immediately.", flush=True)
        logger.info(f"Duplicate processing requested for existing video (ID={existing_video.id}, status={existing_video.status}). Returning record immediately.")
        return existing_video

    # 3. Fetch metadata from YouTube
    print(f"[LOG] Metadata extraction started for URL={url}", flush=True)
    logger.info(f"Metadata extraction started for URL={url}")
    try:
        metadata = await fetch_youtube_metadata(url)
        print(f"[LOG] Metadata extraction completed. Title={metadata.get('title')}", flush=True)
        logger.info(f"Metadata extraction completed. Title={metadata.get('title')}")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to extract video metadata: {str(e)}"
        )

    # 4. Save metadata immediately to DB with 'processing' status
    if existing_video and reprocess:
        # Reprocess / Update existing record
        existing_video.title = metadata["title"]
        existing_video.duration = metadata["duration"]
        existing_video.channel_name = metadata["channel_name"]
        existing_video.thumbnail = metadata["thumbnail"]
        existing_video.published_date = metadata["published_date"]
        existing_video.description = metadata["description"]
        existing_video.url = url
        existing_video.transcript = None
        
        # Update timestamp to move to the top
        from datetime import datetime, timezone
        existing_video.created_at = datetime.now(timezone.utc)
        
        # Clear old chunks from DB and remove old vectors from FAISS index
        from vector_store.vector_store import VectorStoreManager
        VectorStoreManager.remove_video_vectors(str(existing_video.id))
        existing_video.chunks = []
        
        existing_video.status = "processing"
        video_repo.update()
        db.refresh(existing_video)
        video = existing_video
    else:
        # Create new record
        video = video_repo.create_video(
            user_id=current_user.id,
            url=url,
            title=metadata["title"],
            duration=metadata["duration"],
            channel_name=metadata["channel_name"],
            thumbnail=metadata["thumbnail"],
            published_date=metadata["published_date"],
            description=metadata["description"],
            transcript=None,
            status="processing"
        )
    print(f"[LOG] Status updated to 'processing' in DB for video ID={video.id}", flush=True)
    logger.info(f"Status updated to 'processing' in DB for video ID={video.id}")

    # 5. Attempt transcript extraction
    try:
        transcript = await run_in_threadpool(fetch_youtube_transcript, video_id)
        if not transcript or not transcript.strip():
            raise ValueError("Transcript is empty or missing.")
            
        video.transcript = transcript
        print("[TRANSCRIPT] Transcript stored", flush=True)
        logger.info(f"Transcript stored in DB for video ID={video.id}")
        
        # Generate and store summary
        print(f"[LOG] Generating AI summary...", flush=True)
        summary_data = await run_in_threadpool(generate_video_summary, transcript)
        video.summary = json.dumps(summary_data)
        print("[LOG] Summary stored", flush=True)
        
        # Generate chunks, calculate embeddings, save to DB, and add to FAISS
        print(f"[LOG] Chunking transcript and generating embeddings...", flush=True)
        from services.chunking_service import chunk_transcript
        from services.embedding_service import generate_embeddings
        from vector_store.vector_store import VectorStoreManager
        
        chunks_data = chunk_transcript(transcript)
        if chunks_data:
            print(f"[LOG] Generating embeddings for {len(chunks_data)} chunks...", flush=True)
            chunk_texts = [c["chunk_text"] for c in chunks_data]
            embeddings = await run_in_threadpool(generate_embeddings, chunk_texts)
            
            for idx, c in enumerate(chunks_data):
                c["embedding"] = embeddings[idx]
                
            # Save chunks to PostgreSQL
            print(f"[LOG] Saving chunks to PostgreSQL database...", flush=True)
            video_repo.add_video_chunks(video.id, chunks_data)
            
            # Add to FAISS index
            metadata_list = [{"video_id": str(video.id), "chunk_index": c["chunk_index"]} for c in chunks_data]
            VectorStoreManager.add_vectors(embeddings, metadata_list)
            print(f"[LOG] Saved {len(chunks_data)} chunks and updated FAISS index.", flush=True)
        
        # Validation rules for completed status
        if validate_video_completed(video, db):
            video.status = "completed"
            print("[TRANSCRIPT] Processing completed", flush=True)
            logger.info(f"Transcript, summary, and vector embeddings stored successfully. Video processing completed for video ID={video.id}")
        else:
            video.status = "failed"
            print("[ERROR] Completed validation failed: transcript, summary, or chunks missing.", flush=True)
            logger.error(f"Completed validation failed for video {video_id}: transcript, summary, or chunks missing.")
    except Exception as e:
        err_str = str(e)
        if "limit reached" in err_str:
            video.summary = "Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
        else:
            video.transcript = None
            video.summary = f"Transcript processing, summary generation, or embedding failed for video {video_id}: {err_str}"
        # Clean up any database chunks and FAISS vectors in case of failure
        try:
            from vector_store.vector_store import VectorStoreManager
            VectorStoreManager.remove_video_vectors(str(video.id))
            video.chunks = []
        except Exception as cleanup_err:
            logger.error(f"Failed to cleanup chunks after failure: {cleanup_err}")
        video.status = "failed"
        logger.error(f"Transcript processing, summary generation, or embedding failed for video {video_id}: {err_str}", exc_info=True)
        print(f"[ERROR] Transcript processing, summary generation, or embedding failed for video {video_id}: {err_str}", flush=True)

    # Save final status and transcript update
    video_repo.update()
    db.refresh(video)
    print(f"[LOG] Status updated to '{video.status}' in DB", flush=True)
    logger.info(f"Status updated to '{video.status}' in DB")
    return video

@router.get("")
@router.get("/")
@router.get("/list")
async def list_videos(db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    videos = db.query(Video).filter(Video.user_id == current_user.id).order_by(Video.created_at.desc()).all()
    for video in videos:
        # Check if legacy broken video or failed but has transcript
        if video.status == "completed":
            from database.models import VideoChunk
            chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).count()
            if not video.transcript or not video.summary or chunk_count == 0:
                print(f"[LOG] Automatically repairing broken completed video {video.id} on list load", flush=True)
                await self_heal_video_if_needed(video, db)
        elif video.status == "failed" and video.transcript and video.transcript.strip():
            await self_heal_video_if_needed(video, db)
    return videos

@router.get("/details")
async def get_video_details(url: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    video_id = extract_video_id(url)
    if not video_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid YouTube link."
        )
    
    video = None
    user_videos = db.query(Video).filter(Video.user_id == current_user.id).all()
    for v in user_videos:
        if extract_video_id(v.url) == video_id:
            video = v
            break
            
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found in processed library."
        )

    await self_heal_video_if_needed(video, db)

    return {
        "id": str(video.id),
        "title": video.title,
        "channel_name": video.channel_name,
        "thumbnail": video.thumbnail,
        "status": video.status,
        "duration": video.duration,
        "url": video.url,
        "transcript": video.transcript,
        "summary": video.summary,
        "created_at": video.created_at.isoformat() if video.created_at else None,
        "collection_ids": [str(c.id) for c in video.collections]
    }

@router.get("/{video_id}/search")
async def search_video_transcript(
    video_id: uuid.UUID,
    q: str,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print(f"[LOG] Search request received: VideoID={video_id}, query='{q}', limit={limit}", flush=True)
    logger.info(f"Search request received: VideoID={video_id}, query='{q}', limit={limit}")
    
    query_text = q.strip()
    if not query_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty."
        )

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found."
        )

    await self_heal_video_if_needed(video, db)

    if not video.transcript or not video.transcript.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video transcript is not ready."
        )

    # 2. Generate embedding for query
    from services.embedding_service import generate_query_embedding
    try:
        query_emb = await run_in_threadpool(generate_query_embedding, query_text)
    except Exception as e:
        logger.error(f"Failed to generate embedding for query: {e}", exc_info=True)
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate query embedding: {str(e)}"
        )

    # 3. Query FAISS index filtered by video ID
    from vector_store.vector_store import VectorStoreManager
    raw_results = VectorStoreManager.search(query_emb, k=limit * 2, video_id_filter=str(video.id))

    # Resolve immediately against the database to get actual matching records
    from database.models import VideoChunk
    
    resolved_results = []
    retrieved_chunk_indices = set()
    
    if raw_results:
        raw_indices = [r["chunk_index"] for r in raw_results]
        chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id == video.id,
            VideoChunk.chunk_index.in_(raw_indices)
        ).all()
        chunk_map = {c.chunk_index: c for c in chunks}
        
        for r in raw_results:
            c = chunk_map.get(r["chunk_index"])
            if c:
                resolved_results.append({
                    "chunk_index": c.chunk_index,
                    "chunk_text": c.chunk_text,
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "score": r["score"]
                })
                retrieved_chunk_indices.add(c.chunk_index)

    # If the count of resolved chunks is less than limit, fetch database keyword matches
    if len(resolved_results) < limit:
        fallback_chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id == video.id,
            VideoChunk.chunk_text.ilike(f"%{query_text}%")
        ).all()
        
        idx = 0
        for fc in fallback_chunks:
            if fc.chunk_index not in retrieved_chunk_indices:
                resolved_results.append({
                    "chunk_index": fc.chunk_index,
                    "chunk_text": fc.chunk_text,
                    "start_time": fc.start_time,
                    "end_time": fc.end_time,
                    "score": 0.85 - (len(resolved_results) * 0.01)
                })
                retrieved_chunk_indices.add(fc.chunk_index)
                idx += 1
                if len(resolved_results) >= limit:
                    break
                    
    # If still fewer than limit (e.g. 0), fetch the first few chunks of the video as a generic fallback
    if len(resolved_results) < limit:
        generic_chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id == video.id
        ).order_by(VideoChunk.chunk_index).limit(limit).all()
        
        idx = 0
        for gc in generic_chunks:
            if gc.chunk_index not in retrieved_chunk_indices:
                resolved_results.append({
                    "chunk_index": gc.chunk_index,
                    "chunk_text": gc.chunk_text,
                    "start_time": gc.start_time,
                    "end_time": gc.end_time,
                    "score": 0.50 - (len(resolved_results) * 0.01)
                })
                retrieved_chunk_indices.add(gc.chunk_index)
                idx += 1
                if len(resolved_results) >= limit:
                    break

    # Sort results by score descending
    resolved_results.sort(key=lambda x: x["score"], reverse=True)
    return resolved_results[:limit]

@router.post("/{video_id}/chat")
async def chat_with_video(
    video_id: uuid.UUID,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    import os
    print(f"[LOG] Chat request received: VideoID={video_id}, question='{payload.question}'", flush=True)
    logger.info(f"Chat request received: VideoID={video_id}, question='{payload.question}'")
    
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found."
        )

    await self_heal_video_if_needed(video, db)

    if not video.transcript or not video.transcript.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Video transcript is not ready."
        )

    # 2. Generate embedding for query
    from services.embedding_service import generate_query_embedding
    try:
        query_emb = await run_in_threadpool(generate_query_embedding, question)
    except Exception as e:
        logger.error(f"Failed to generate embedding for query: {e}", exc_info=True)
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate query embedding: {str(e)}"
        )

    # 3. Query FAISS index filtered by video ID (get top 5 chunks)
    from vector_store.vector_store import VectorStoreManager
    raw_results = VectorStoreManager.search(query_emb, k=5, video_id_filter=str(video.id))

    from database.models import VideoChunk
    retrieved_texts = []
    retrieved_chunk_indices = set()
    
    if raw_results:
        # Resolve raw FAISS results against DB
        raw_indices = [r["chunk_index"] for r in raw_results]
        chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id == video.id,
            VideoChunk.chunk_index.in_(raw_indices)
        ).all()
        chunk_map = {c.chunk_index: c for c in chunks}
        
        for r in raw_results:
            c = chunk_map.get(r["chunk_index"])
            if c:
                retrieved_texts.append(c.chunk_text)
                retrieved_chunk_indices.add(c.chunk_index)

    # 4. Fallback search / supplement context if FAISS returned fewer than 3 chunks
    if len(retrieved_texts) < 3:
        # Keyword matching fallback
        words = [w.strip() for w in question.split() if len(w.strip()) > 3]
        fallback_chunks = []
        if words:
            from sqlalchemy import or_
            filters = [VideoChunk.chunk_text.ilike(f"%{w}%") for w in words]
            fallback_chunks = db.query(VideoChunk).filter(
                VideoChunk.video_id == video.id,
                or_(*filters)
            ).all()
            
        for fc in fallback_chunks:
            if fc.chunk_index not in retrieved_chunk_indices:
                retrieved_texts.append(fc.chunk_text)
                retrieved_chunk_indices.add(fc.chunk_index)
                if len(retrieved_texts) >= 5:
                    break
                
        # If still empty or fewer than 3, load first 5 chunks of the video
        if len(retrieved_texts) < 3:
            generic_chunks = db.query(VideoChunk).filter(
                VideoChunk.video_id == video.id
            ).order_by(VideoChunk.chunk_index).limit(5).all()
            for gc in generic_chunks:
                if gc.chunk_index not in retrieved_chunk_indices:
                    retrieved_texts.append(gc.chunk_text)
                    retrieved_chunk_indices.add(gc.chunk_index)
                    if len(retrieved_texts) >= 5:
                        break

    context_text = "\n\n".join(retrieved_texts)

    # 5. Send retrieved chunks + question to Gemini
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GEMINI_API_KEY is not configured on the backend."
        )

    prompt = (
        "You are an AI assistant designed to answer questions about a video based on its transcript segments.\n"
        "Here are the most relevant transcript segments from the video:\n"
        "=====================\n"
        f"{context_text}\n"
        "=====================\n"
        f"Question: {question}\n\n"
        "Please answer the question accurately and concisely, relying ONLY on the provided transcript context. "
        "Do not make up facts outside of the context. If the answer cannot be found in the context, state that you do not have enough information."
    )

    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload_gemini = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    import time
    import httpx

    response = None
    error_msg = ""
    for attempt in range(3):
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(url, json=payload_gemini)
                if response.status_code == 200:
                    break
                
                error_msg = f"Gemini API returned status {response.status_code}: {response.text}"
                logger.warning(f"Gemini API chat attempt {attempt+1} failed: {error_msg}")
                if response.status_code in [429, 503, 504, 524]:
                    time.sleep(1.5 ** attempt)
                    continue
                else:
                    break
        except httpx.RequestError as e:
            error_msg = str(e)
            logger.warning(f"Gemini API chat connection attempt {attempt+1} failed: {error_msg}")
            time.sleep(1.5 ** attempt)
            continue

    try:
        if response and response.status_code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        if not response or response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini API error: {error_msg or 'Connection failed'}"
            )
        data = response.json()
        answer = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return {"response": answer}
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error communicating with Gemini during chat: {e}", exc_info=True)
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating answer: {str(e)}"
        )
def get_video_topics(video) -> list[str]:
    topics = []
    text_to_check = f"{video.title or ''} {video.description or ''} {video.summary or ''} {video.channel_name or ''}".lower()
    
    # Psychology
    if any(k in text_to_check for k in ["psychology", "body language", "behavior", "mind", "pose", "cognitive", "brain", "mental"]):
        topics.append("Psychology")
    # Stress
    if any(k in text_to_check for k in ["stress", "calm", "cortisol", "adrenaline", "anxiety", "pressure"]):
        topics.append("Stress")
    # Productivity
    if any(k in text_to_check for k in ["productivity", "focus", "work", "perform", "efficiency", "achieve"]):
        topics.append("Productivity")
    # Leadership
    if any(k in text_to_check for k in ["leadership", "leader", "power", "influence", "boss", "manage"]):
        topics.append("Leadership")
    # Music
    if any(k in text_to_check for k in ["music", "song", "track", "singer", "rap", "rhythm", "beat", "musical", "lyric"]):
        topics.append("Music")
    # Communication
    if any(k in text_to_check for k in ["communication", "talk", "speaking", "speech", "conversation", "listen", "verbal", "nonverbal", "express"]):
        topics.append("Communication")
        
    return topics
async def call_gemini_with_retry(url: str, payload: dict, max_retries: int = 3, backoff_factor: float = 2.0) -> httpx.Response:
    import asyncio
    import httpx
    print("[LOG] Gemini request sent", flush=True)
    async with httpx.AsyncClient(timeout=30.0) as client:
        for attempt in range(max_retries + 1):
            try:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    print("[LOG] Gemini response received", flush=True)
                    return response
                
                # If status code is 503, 502, 504, or 429
                if response.status_code in [429, 502, 503, 504] and attempt < max_retries:
                    sleep_time = backoff_factor ** attempt
                    logger.warning(f"Gemini API returned {response.status_code}. Retrying in {sleep_time} seconds (attempt {attempt + 1}/{max_retries + 1})...")
                    print(f"[LOG] Gemini API returned {response.status_code}. Retrying in {sleep_time}s...", flush=True)
                    await asyncio.sleep(sleep_time)
                    continue
                return response
            except (httpx.RequestError, httpx.TimeoutException) as exc:
                if attempt < max_retries:
                    sleep_time = backoff_factor ** attempt
                    logger.warning(f"Gemini API connection error: {exc}. Retrying in {sleep_time} seconds (attempt {attempt + 1}/{max_retries + 1})...")
                    print(f"[LOG] Gemini API connection error: {exc}. Retrying in {sleep_time}s...", flush=True)
                    await asyncio.sleep(sleep_time)
                    continue
                raise exc

@router.get("/filters")
async def get_search_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    from database.models import Video, Collection
    completed_videos = db.query(Video).filter(Video.status == "completed").all()
    
    # 1. Unique channel names
    channels = sorted(list({v.channel_name for v in completed_videos if v.channel_name}))
    
    # 2. Unique topics
    topics_set = set()
    for v in completed_videos:
        topics_set.update(get_video_topics(v))
    topics = sorted(list(topics_set))
    
    # 3. Collections
    collections_db = db.query(Collection).filter(Collection.user_id == current_user.id).all()
    collections = [{"id": str(c.id), "name": c.name} for c in collections_db]
    
    return {
        "channels": channels,
        "topics": topics,
        "collections": collections
    }
@router.get("/search-kb")
async def search_knowledge_base(
    q: str,
    limit: int = 10,
    collection_id: str | None = None,
    channel: str | None = None,
    topic: str | None = None,
    date_range: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print("[LOG] Semantic search started", flush=True)
    print("Received filters:", flush=True)
    print(f"channel={channel}", flush=True)
    print(f"topic={topic}", flush=True)
    print(f"collection={collection_id}", flush=True)
    print(f"date={date_range}", flush=True)
    logger.info(f"KB Search request received: query='{q}', limit={limit}, collection_id={collection_id}, channel={channel}, topic={topic}, date_range={date_range}")
    
    query_text = q.strip()
    if not query_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty."
        )

    # 1. Fetch completed videos for current user to apply filters
    from database.models import Video
    video_query = db.query(Video).filter(Video.user_id == current_user.id, Video.status == "completed")
    
    # Apply channel filter if present with required logs
    if channel:
        videos_before_channel = video_query.all()
        print("Channel filter applied", flush=True)
        print(f"Videos before filter: {[v.title for v in videos_before_channel]}", flush=True)
        video_query = video_query.filter(Video.channel_name == channel)
        videos_after_channel = video_query.all()
        print(f"Videos after filter: {[v.title for v in videos_after_channel]}", flush=True)
        
    # Apply collection filter if present
    if collection_id:
        from database.models import CollectionVideo
        video_query = video_query.join(CollectionVideo, CollectionVideo.video_id == Video.id).filter(CollectionVideo.collection_id == collection_id)
        
    videos = video_query.all()
    
    # Filter by topic if present
    if topic:
        videos = [v for v in videos if topic.lower() in [t.lower() for t in get_video_topics(v)]]
        
    # Filter by date if present
    if date_range and date_range != "all":
        from datetime import datetime, timedelta
        def is_within_days(dt: datetime, days: int) -> bool:
            if dt is None:
                return False
            now = datetime.now(dt.tzinfo)
            return now - dt <= timedelta(days=days)
            
        if date_range == "30days":
            videos = [v for v in videos if is_within_days(v.created_at, 30)]
        elif date_range == "90days":
            videos = [v for v in videos if is_within_days(v.created_at, 90)]
            
    print(f"[LOG] Filters applied. Matching video count: {len(videos)}", flush=True)
    print(f"[LOG] Filters applied", flush=True)
    
    # If no videos match the filters, return empty results immediately
    if not videos:
        print("[LOG] Results filtered. No videos matched the filters.", flush=True)
        print("\nResults before filtering:", flush=True)
        print("\nResults after filtering:", flush=True)
        return []
        
    allowed_video_ids = {str(v.id) for v in videos}

    # 2. Generate embedding for query
    from services.embedding_service import generate_query_embedding
    try:
        query_emb = await run_in_threadpool(generate_query_embedding, query_text)
    except Exception as e:
        logger.error(f"Failed to generate embedding for query: {e}", exc_info=True)
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate query embedding: {str(e)}"
        )

    # 3. Search FAISS index globally
    from vector_store.vector_store import VectorStoreManager
    print("[LOG] FAISS search executed", flush=True)
    
    # Fetch k=limit*10 candidates so we have enough chunks after filtering
    search_results = VectorStoreManager.search(query_emb, k=limit * 10)
    
    # Restrict Results According To Filters and similarity score threshold (>= 0.55)
    filtered_results = [r for r in search_results if r["video_id"] in allowed_video_ids and r["score"] >= 0.55]
    
    # Keyword fallback if fewer than limit results are found
    if len(filtered_results) < limit:
        existing_video_ids = {r["video_id"] for r in filtered_results}
        from database.models import VideoChunk
        fallback_chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id.in_(list(allowed_video_ids)),
            VideoChunk.chunk_text.ilike(f"%{query_text}%")
        ).all()
        
        fallback_grouped = {}
        for c in fallback_chunks:
            vid_id = str(c.video_id)
            if vid_id not in existing_video_ids and vid_id not in fallback_grouped:
                fallback_grouped[vid_id] = {
                    "chunk_index": c.chunk_index,
                    "score": 0.85
                }
                
        for vid_id, data in fallback_grouped.items():
            filtered_results.append({
                "video_id": vid_id,
                "chunk_index": data["chunk_index"],
                "score": data["score"]
            })
    print("[LOG] Results filtered", flush=True)
    
    # Print the verification logs for raw and filtered results
    print("\nResults before filtering:", flush=True)
    for r in search_results:
        print(f" - video_id={r['video_id']}, chunk_index={r['chunk_index']}, score={r['score']}", flush=True)
        
    print("\nResults after filtering:", flush=True)
    for r in filtered_results:
        print(f" - video_id={r['video_id']}, chunk_index={r['chunk_index']}, score={r['score']}", flush=True)

    # Group results by video_id, taking the top scoring chunk per video
    grouped_results = {}
    for r in filtered_results:
        vid_id = r["video_id"]
        if vid_id not in grouped_results:
            grouped_results[vid_id] = {
                "chunk_index": r["chunk_index"],
                "score": r["score"]
            }
            if len(grouped_results) >= limit:
                break

    # 4. Fetch actual chunk texts and video details from DB
    response_data = []
    from database.models import VideoChunk
    for vid_id, data in grouped_results.items():
        # video is already in our list of allowed videos
        video = next(v for v in videos if str(v.id) == vid_id)
        
        chunk = db.query(VideoChunk).filter(
            VideoChunk.video_id == video.id,
            VideoChunk.chunk_index == data["chunk_index"]
        ).first()
        
        if chunk:
            response_data.append({
                "video_id": str(video.id),
                "video_title": video.title,
                "channel_name": video.channel_name,
                "thumbnail": video.thumbnail,
                "score": data["score"],
                "excerpt": chunk.chunk_text
            })
    # Sort final grouped results by score descending
    response_data.sort(key=lambda x: x["score"], reverse=True)
    print(f"[LOG] Results returned: {len(response_data)} results", flush=True)
    print(f"[LOG] Results returned", flush=True)
    return response_data

@router.post("/compare")
async def compare_videos_endpoint(
    payload: CompareVideosRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    import os
    print("[LOG] Comparison started", flush=True)
    print(f"[LOG] Compare request received: URLs={payload.video_urls}, question='{payload.question}'", flush=True)
    logger.info(f"Compare request received: URLs={payload.video_urls}, question='{payload.question}'")
    
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )
        
    urls = [url.strip() for url in payload.video_urls if url.strip()]
    if not urls:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one video URL must be provided."
        )

    # 1. Fetch videos and verify ownership/status
    video_repo = VideoRepository(db)
    target_videos = []
    video_ids = []
    
    for url in urls:
        vid_id = extract_video_id(url)
        video = None
        if vid_id:
            for v in db.query(Video).all():
                if extract_video_id(v.url) == vid_id:
                    video = v
                    break
        if not video:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Video not found in library: {url}"
            )
        if video.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Video transcript is not ready yet: {video.title}"
            )
        target_videos.append(video)
        video_ids.append(str(video.id))

    print("[LOG] Videos loaded", flush=True)

    # 2. Generate embedding for query
    from services.embedding_service import generate_query_embedding
    try:
        query_emb = await run_in_threadpool(generate_query_embedding, question)
    except Exception as e:
        logger.error(f"Failed to generate embedding for query: {e}", exc_info=True)
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate query embedding: {str(e)}"
        )

    # 3. Retrieve relevant chunks *specifically* for each target video to ensure comparisons work across all chosen videos
    from vector_store.vector_store import VectorStoreManager
    from database.models import VideoChunk
    top_filtered = []
    for video_id in video_ids:
        raw_results = VectorStoreManager.search(query_emb, k=5, video_id_filter=video_id)
        
        # Resolve raw FAISS results against DB
        resolved_vid_results = []
        retrieved_chunk_indices = set()
        
        if raw_results:
            raw_indices = [r["chunk_index"] for r in raw_results]
            chunks = db.query(VideoChunk).filter(
                VideoChunk.video_id == uuid.UUID(video_id),
                VideoChunk.chunk_index.in_(raw_indices)
            ).all()
            chunk_map = {c.chunk_index: c for c in chunks}
            
            for r in raw_results:
                c = chunk_map.get(r["chunk_index"])
                if c:
                    resolved_vid_results.append({
                        "video_id": video_id,
                        "chunk_index": c.chunk_index,
                        "score": r["score"]
                    })
                    retrieved_chunk_indices.add(c.chunk_index)
                    
        # Fallback if we resolved fewer than 3 chunks from FAISS
        if len(resolved_vid_results) < 3:
            words = [w.strip() for w in question.split() if len(w.strip()) > 3]
            fallback_chunks = []
            if words:
                from sqlalchemy import or_
                filters = [VideoChunk.chunk_text.ilike(f"%{w}%") for w in words]
                fallback_chunks = db.query(VideoChunk).filter(
                    VideoChunk.video_id == uuid.UUID(video_id),
                    or_(*filters)
                ).all()
                
            for fc in fallback_chunks:
                if fc.chunk_index not in retrieved_chunk_indices:
                    resolved_vid_results.append({
                        "video_id": video_id,
                        "chunk_index": fc.chunk_index,
                        "score": 0.85 - (len(resolved_vid_results) * 0.05)
                    })
                    retrieved_chunk_indices.add(fc.chunk_index)
                    if len(resolved_vid_results) >= 5:
                        break
                        
            # If still fewer than 3 chunks, load first 5 chunks of the video
            if len(resolved_vid_results) < 3:
                generic_chunks = db.query(VideoChunk).filter(
                    VideoChunk.video_id == uuid.UUID(video_id)
                ).order_by(VideoChunk.chunk_index).limit(5).all()
                for gc in generic_chunks:
                    if gc.chunk_index not in retrieved_chunk_indices:
                        resolved_vid_results.append({
                            "video_id": video_id,
                            "chunk_index": gc.chunk_index,
                            "score": 0.50 - (len(resolved_vid_results) * 0.05)
                        })
                        retrieved_chunk_indices.add(gc.chunk_index)
                        if len(resolved_vid_results) >= 5:
                            break
                            
        top_filtered.extend(resolved_vid_results)
        
    top_filtered.sort(key=lambda x: x["score"], reverse=True)
    
    context_text = ""
    if top_filtered:
        # Fetch chunk details from DB
        chunk_indices = [r["chunk_index"] for r in top_filtered]
        chunks = db.query(VideoChunk).filter(
            VideoChunk.video_id.in_(video_ids),
            VideoChunk.chunk_index.in_(chunk_indices)
        ).all()
        
        # Map by (video_id, chunk_index) to prevent the bug of cross-matching indices
        chunk_map = {(str(c.video_id), c.chunk_index): c for c in chunks}
        
        # Build prompt segments grouped by video title
        video_chunks_dict = {str(v.id): [] for v in target_videos}
        for r in top_filtered:
            c = chunk_map.get((r["video_id"], r["chunk_index"]))
            if c:
                video_chunks_dict[r["video_id"]].append(c.chunk_text)
                
        # Format context
        context_parts = []
        for video in target_videos:
            vid_str = str(video.id)
            if video_chunks_dict[vid_str]:
                video_context = f"Video Title: {video.title}\nRelevant segments:\n"
                for chunk_text in video_chunks_dict[vid_str]:
                    video_context += f"- {chunk_text}\n"
                context_parts.append(video_context)
        context_text = "\n\n".join(context_parts)

    print("[LOG] Transcript retrieved", flush=True)

    # 4. Generate comparison synthesis via Gemini
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GEMINI_API_KEY is not configured on the backend."
        )

    prompt = (
        "You are an expert AI assistant designed to compare, contrast, and synthesize information across multiple videos.\n"
        "Here are the relevant transcript segments from the selected videos:\n"
        "=====================\n"
        f"{context_text}\n"
        "=====================\n"
        f"Question: {question}\n\n"
        "Please provide a synthesized comparison and analysis answering the question based on the provided video segments. "
        "Highlight points of consensus, key differences, and unique arguments from each video. Rely only on the provided context."
    )

    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload_gemini = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    try:
        response = await call_gemini_with_retry(url, payload_gemini)
        if response.status_code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        if response.status_code != 200:
            logger.error(f"Gemini API error during compare: {response.text}")
            raise HTTPException(
                status_code=status.HTTP_524_A_TIMEOUT_OCCURRED if response.status_code == 504 else status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini API returned status {response.status_code}"
            )
        data = response.json()
        answer = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        print("[LOG] Comparison generated", flush=True)
        return {"response": answer}
    except Exception as e:
        logger.error(f"Error communicating with Gemini during compare: {e}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        if "limit reached" in str(e):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI processing limit reached. Please try again later or configure a new Gemini API key."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating comparison: {str(e)}"
        )

@router.get("/{video_id}/export/pdf")
async def export_video_pdf(
    video_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    from api.reports import export_pdf
    return await export_pdf(video_id=video_id, db=db, current_user=current_user)

@router.get("/global-search")
async def global_search(
    q: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    from sqlalchemy import or_
    print(f"[LOG] Global Search executed: query='{q}'", flush=True)
    logger.info(f"Global Search executed: query='{q}'")
    
    if not q.strip():
        return []
        
    term = f"%{q.strip()}%"
    videos = db.query(Video).filter(
        Video.user_id == current_user.id
    ).filter(
        or_(
            Video.title.ilike(term),
            Video.channel_name.ilike(term),
            Video.transcript.ilike(term),
            Video.summary.ilike(term)
        )
    ).all()
    
    results = []
    for v in videos:
        results.append({
            "id": str(v.id),
            "title": v.title,
            "channel_name": v.channel_name,
            "thumbnail": v.thumbnail,
            "status": v.status,
            "url": v.url,
            "created_at": v.created_at.isoformat() if v.created_at else None
        })
    return results



