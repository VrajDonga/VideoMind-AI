import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import Video, Collection, CollectionVideo

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    cols = db.query(Collection).all()
    print(f"Total collections: {len(cols)}")
    for c in cols:
        print(f"Collection ID: {c.id}, Name: {c.name}, User ID: {c.user_id}")
        print(f"  Videos relationship count: {len(c.videos)}")
        for v in c.videos:
            print(f"    Linked Video: {v.title} (ID: {v.id})")
        print("-" * 50)
        
    assocs = db.query(CollectionVideo).all()
    print(f"Total rows in collection_videos table: {len(assocs)}")
    for a in assocs:
        print(f"  Collection ID: {a.collection_id}, Video ID: {a.video_id}")
        
finally:
    db.close()
