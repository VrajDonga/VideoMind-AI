import os
import sys

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.config import SessionLocal
from database.models import Video, VideoChunk, User

db = SessionLocal()
try:
    print("Videos in DB:")
    videos = db.query(Video).all()
    for v in videos:
        user = db.query(User).filter(User.id == v.user_id).first()
        email = user.email if user else "No User"
        chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == v.id).count()
        print(f"ID: {v.id}")
        print(f"  Title: {v.title}")
        print(f"  Status: {v.status}")
        print(f"  User: {email}")
        print(f"  Chunk count: {chunk_count}")
        print("-" * 40)
finally:
    db.close()
