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
from database.models import User, Video
from api.video import chat_with_video
from api.models import ChatRequest
from vector_store.vector_store import VectorStoreManager

async def main():
    print("Initializing VectorStoreManager...")
    VectorStoreManager.initialize(SessionLocal)
    
    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()
    
    try:
        # Find Amy Cuddy video
        video = db.query(Video).filter(Video.title.like("%Amy Cuddy%")).first()
        if not video:
            print("ERROR: Amy Cuddy video not found in database!")
            return
            
        print(f"Testing Chat with Video: ID={video.id}, Title='{video.title}'")
        
        # We need a user to act as current_user
        user = db.query(User).filter(User.id == video.user_id).first()
        if not user:
            user = db.query(User).first()
            
        payload = ChatRequest(question="What is a power pose?")
        
        print("\nCalling chat_with_video...")
        result = await chat_with_video(
            video_id=video.id,
            payload=payload,
            db=db,
            current_user=user
        )
        
        print("\n[Chat API Response]:")
        print(result.get("response"))
        print("\nVerification Successful!")
        
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
