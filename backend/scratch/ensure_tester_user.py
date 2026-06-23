import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import User, Video

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    # Check if tester user exists
    tester = db.query(User).filter(User.email == "tester@example.com").first()
    if not tester:
        # Create tester user
        tester = User(
            email="tester@example.com",
            username="tester",
            is_active=True
        )
        db.add(tester)
        db.commit()
        print("Created tester user successfully.")
    else:
        print("Tester user already exists.")
        
    # Also, let's make sure tester user owns the videos or we copy videos/chunks to the tester user
    # so they can query them. In PostgreSQL, video has user_id. Let's see if we should associate
    # the existing videos with the tester user so they can view and search them in the KB!
    vraj_user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
    if vraj_user:
        videos = db.query(Video).filter(Video.user_id == vraj_user.id).all()
        print(f"Vraj user has {len(videos)} videos. Re-associating/copying to tester user...")
        for v in videos:
            # Let's update user_id to tester.id so the tester user owns them!
            v.user_id = tester.id
        db.commit()
        print("Videos updated to be owned by tester user.")
    else:
        print("Vraj user not found.")
        
finally:
    db.close()
