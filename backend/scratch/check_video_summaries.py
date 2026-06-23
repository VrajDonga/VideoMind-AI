import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import Video, User, VideoChunk

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    users = db.query(User).all()
    print("USERS IN DATABASE:")
    for u in users:
        print(f"User ID: {u.id}, Email: {u.email}, Username: {u.username}")
    print("-" * 55)

    videos = db.query(Video).all()
    print("VIDEOS IN DATABASE:")
    for v in videos:
        owner = db.query(User).filter(User.id == v.user_id).first()
        chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == v.id).count()
        print(f"ID: {v.id}")
        print(f"  Title: {v.title}")
        print(f"  Owner Email: {owner.email if owner else 'None'}")
        print(f"  Status: {v.status}")
        print(f"  Has Summary: {v.summary is not None}")
        if v.summary:
            print(f"  Summary: {v.summary[:200]}...")
        else:
            print(f"  Summary: None")
        print(f"  Chunk Count: {chunk_count}")
        print("-" * 55)
finally:
    db.close()
