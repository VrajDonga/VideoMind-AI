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

from database.config import DATABASE_URL
from database.models import User, Video
from api.video import process_video
from api.models import ProcessVideoRequest

async def main():
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        # 1. Fetch a user from the DB
        user = db.query(User).first()
        if not user:
            print("No users found in database. Creating a test user...")
            import uuid
            user = User(id=uuid.uuid4(), email="test@videomind.ai", username="testuser", is_active=True)
            db.add(user)
            db.commit()
            db.refresh(user)
            
        print(f"Using user: ID={user.id}, Username={user.username}")
        
        # 2. Define a YouTube video that we haven't processed yet or we force reprocess
        # Let's use a short video
        video_id = "1a5nyrMtRsk"
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        # We delete any existing video record with this URL to simulate a fresh first-time run
        existing = db.query(Video).filter(Video.user_id == user.id, Video.url.like(f"%{video_id}%")).all()
        for record in existing:
            print(f"Deleting existing video record: {record.id}")
            db.delete(record)
        db.commit()
        db.expire_all()
        
        # 3. Create process payload with reprocess = False
        payload = ProcessVideoRequest(url=url, reprocess=False)
        
        print("Invoking process_video directly...")
        # Since process_video is async, we await it
        result = await process_video(payload, db, user)
        print("process_video returned result status:", result.status)
        
        # 4. Fetch the record from DB and assert summary exists
        db.refresh(result)
        summary_len = len(result.summary) if result.summary else 0
        print(f"LENGTH(summary): {summary_len}")
        if result.summary:
            import json
            summary_obj = json.loads(result.summary)
            print("Summary keys present:", list(summary_obj.keys()))
            print("Quick points count:", len(summary_obj.get("quick", [])))
            print("Detailed sections count:", len(summary_obj.get("detailed", [])))
            print("Executive Summary sample:", summary_obj.get("executive")[:200])
        
        assert summary_len > 0, "Verification Failed: summary length is 0 or None!"
        print("VERIFICATION SUCCESSFUL!")
        
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
