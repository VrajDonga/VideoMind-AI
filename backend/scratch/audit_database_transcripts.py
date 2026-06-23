import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.config import DATABASE_URL
from database.models import Video

def audit_transcripts():
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        videos = db.query(Video).filter(Video.status == "completed").all()
        out_path = os.path.join(backend_dir, "scratch", "db_audit.txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"Total completed videos: {len(videos)}\n")
            for v in videos:
                f.write(f"\n==========================================\n")
                f.write(f"Video ID: {v.id}\n")
                f.write(f"Title: {v.title}\n")
                f.write(f"Transcript length: {len(v.transcript) if v.transcript else 0}\n")
                
                if v.transcript:
                    f.write(f"Transcript (first 500): {v.transcript[:500]}\n")
                else:
                    f.write("Transcript is NULL\n")
        print(f"Audited successfully. Written to {out_path}")
    finally:
        db.close()

if __name__ == "__main__":
    audit_transcripts()
