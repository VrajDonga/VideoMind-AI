import asyncio
import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from database.config import SessionLocal
from database.models import Video
from api.video import self_heal_video_if_needed

async def main():
    db = SessionLocal()
    try:
        videos = db.query(Video).all()
        for v in videos:
            print(f"Checking video: {v.title} (ID={v.id}, Status={v.status})")
            await self_heal_video_if_needed(v, db)
            print(f"After self-heal: {v.title} (ID={v.id}, Status={v.status}, Transcript is None={v.transcript is None})")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
