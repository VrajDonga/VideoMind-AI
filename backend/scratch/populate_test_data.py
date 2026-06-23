import os
import sys

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.config import SessionLocal
from database.models import User, Video, Collection, CollectionVideo

def populate():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
        if not user:
            print("ERROR: User vrajdonga81@gmail.com not found.")
            return
            
        # 1. Check/Insert video
        url = "https://www.youtube.com/watch?v=Ks-_Mh1QhMc"
        video = db.query(Video).filter(Video.user_id == user.id, Video.url == url).first()
        if not video:
            video = Video(
                user_id=user.id,
                url=url,
                title="Your Body Language May Shape Who You Are | Amy Cuddy | TED",
                channel_name="TED",
                duration=1260,
                status="completed",
                thumbnail="https://i.ytimg.com/vi/Ks-_Mh1QhMc/hqdefault.jpg"
            )
            db.add(video)
            db.commit()
            db.refresh(video)
            print(f"Created video: {video.title}")
        else:
            print(f"Video already exists: {video.title}")
            
        # 2. Check/Insert collection
        collection = db.query(Collection).filter(Collection.user_id == user.id, Collection.name == "TED Talks").first()
        if not collection:
            collection = Collection(
                user_id=user.id,
                name="TED Talks",
                description="TED Talks Collection"
            )
            db.add(collection)
            db.commit()
            db.refresh(collection)
            print(f"Created collection: {collection.name}")
        else:
            print(f"Collection already exists: {collection.name}")
            
        # 3. Link video to collection
        link = db.query(CollectionVideo).filter(
            CollectionVideo.collection_id == collection.id,
            CollectionVideo.video_id == video.id
        ).first()
        if not link:
            link = CollectionVideo(
                collection_id=collection.id,
                video_id=video.id
            )
            db.add(link)
            db.commit()
            print("Linked video to collection.")
        else:
            print("Video already linked to collection.")
            
        print("Test data populated successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    populate()
