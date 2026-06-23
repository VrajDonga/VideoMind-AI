import os
import sys

# Get backend dir (parent of parent of this scratch file)
scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import Video

print("DATABASE_URL:", DATABASE_URL)
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    videos = db.query(Video).all()
    print(f"Total videos: {len(videos)}")
    for v in videos:
        print(f"ID: {v.id}")
        print(f"  URL: {v.url}")
        print(f"  Title: {v.title}")
        print(f"  Status: {v.status}")
        print(f"  Transcript is None: {v.transcript is None}")
        print("-" * 50)
finally:
    db.close()
