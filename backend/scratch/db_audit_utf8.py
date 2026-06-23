import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import Video

print("Engine connecting to:", DATABASE_URL)
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    videos = db.query(Video).all()
    print(f"Total videos found: {len(videos)}")
    for idx, v in enumerate(videos):
        print(f"\n[{idx+1}] Video ID: {v.id}")
        print(f"    URL: {v.url}")
        print(f"    Title: {repr(v.title)}")
        print(f"    Status: {v.status}")
        if v.transcript:
            length = len(v.transcript)
            print(f"    Transcript length: {length}")
            # Check for non-ASCII characters or '?' characters
            question_marks = v.transcript.count('?')
            ratio = question_marks / length if length > 0 else 0
            print(f"    Question marks count: {question_marks} ({ratio:.2%})")
            
            # Print sample ord values of first few characters
            sample = v.transcript[:100]
            ords = [ord(c) for c in sample]
            print(f"    First 100 character ords: {ords}")
            # Use backslashreplace to show actual unicode escape characters safely
            safe_preview = sample.encode('ascii', errors='backslashreplace').decode('ascii')
            print(f"    First 100 characters preview (escaped): {safe_preview}")
        else:
            print("    Transcript is None/empty")
except Exception as e:
    print("Error during execution:", e)
finally:
    db.close()
