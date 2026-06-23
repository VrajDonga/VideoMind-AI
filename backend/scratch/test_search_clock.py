import os
import sys
import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from database.config import DATABASE_URL, SessionLocal
from database.models import User, Video, VideoChunk
from api.video import search_video_transcript
from vector_store.vector_store import VectorStoreManager

async def main():
    VectorStoreManager.initialize(SessionLocal)
    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()
    
    try:
        video = db.query(Video).filter(Video.title.like("%Clock and Calendar%")).first()
        if not video:
            print("Video not found!")
            return
            
        print(f"Video ID: {video.id}, Title: {video.title}")
        user = db.query(User).filter(User.id == video.user_id).first()
        
        # Test search
        results = await search_video_transcript(
            video_id=video.id,
            q="clock",
            limit=5,
            db=db,
            current_user=user
        )
        
        print(f"\n--- Search results for 'clock' (limit=5) ---")
        print(f"Total results: {len(results)}")
        for idx, r in enumerate(results):
            print(f"{idx+1}. Score: {r['score']:.4f}, Start: {r['start_time']}, End: {r['end_time']}")
            print(f"Text: {r['chunk_text'][:200]}...")
            
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
