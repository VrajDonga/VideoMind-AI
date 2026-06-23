import os
import sys
import uuid
import time

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from database.config import SessionLocal
from database.models import User, Video
from utils.security import generate_session_token

def test_duplicates_flow():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
    if not user:
        print("ERROR: Test user not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # Clean up user's videos to start fresh
    db.query(Video).filter(Video.user_id == user.id).delete()
    db.commit()
    print("[OK] Cleared user videos for duplicate check.")

    # 1. Process Video A (first time)
    # Since we mock youtube calls, it returns immediately
    print("\n--- Processing Video A first time ---")
    url_a = "https://www.youtube.com/watch?v=1a5nyrMtRsk"
    res1 = client.post("/api/video/process", headers=headers, json={"url": url_a, "reprocess": False})
    assert res1.status_code == 200
    video_a_1 = res1.json()
    print(f"Video A (first): ID={video_a_1['id']}, URL={video_a_1['url']}, CreatedAt={video_a_1.get('created_at')}")

    # Check database counts
    count1 = db.query(Video).filter(Video.user_id == user.id).count()
    assert count1 == 1
    print(f"[OK] Database has {count1} video record.")

    # 2. Process Video A (second time, different URL format)
    # Ensure it maps to the same video and does not create a duplicate
    print("\n--- Processing Video A second time (different URL format) ---")
    url_a_alt = "https://youtu.be/1a5nyrMtRsk?si=xyz"
    time.sleep(1) # sleep to allow timestamp change to be noticeable
    res2 = client.post("/api/video/process", headers=headers, json={"url": url_a_alt, "reprocess": False})
    assert res2.status_code == 200
    video_a_2 = res2.json()
    print(f"Video A (second): ID={video_a_2['id']}, URL={video_a_2['url']}, CreatedAt={video_a_2.get('created_at')}")
    
    # Assert ID is identical and counts remain 1
    assert video_a_1["id"] == video_a_2["id"]
    count2 = db.query(Video).filter(Video.user_id == user.id).count()
    assert count2 == 1
    print(f"[OK] Reused existing row. Database has {count2} video record.")

    # 3. Process Video B
    print("\n--- Processing Video B ---")
    url_b = "https://www.youtube.com/watch?v=Ks-_Mh1QhMc"
    res_b = client.post("/api/video/process", headers=headers, json={"url": url_b, "reprocess": False})
    assert res_b.status_code == 200
    video_b = res_b.json()
    print(f"Video B: ID={video_b['id']}, URL={video_b['url']}, CreatedAt={video_b.get('created_at')}")

    # Assert list has 2 videos, Video B at index 0 (newest)
    res_list_1 = client.get("/api/video/list", headers=headers)
    list_1 = res_list_1.json()
    assert len(list_1) == 2
    assert list_1[0]["id"] == video_b["id"]
    assert list_1[1]["id"] == video_a_1["id"]
    print("[OK] Video B at the top of list (index 0).")

    # 4. Process Video A again (third time)
    # Ensure it updates created_at and moves it to index 0 (top) of lists
    print("\n--- Processing Video A again (third time) ---")
    time.sleep(1)
    res3 = client.post("/api/video/process", headers=headers, json={"url": url_a, "reprocess": False})
    assert res3.status_code == 200
    
    # Assert list has 2 videos, Video A at index 0 (moved to top)
    res_list_2 = client.get("/api/video/list", headers=headers)
    list_2 = res_list_2.json()
    assert len(list_2) == 2
    assert list_2[0]["id"] == video_a_1["id"]
    assert list_2[1]["id"] == video_b["id"]
    print("[OK] Video A successfully moved to the top of list (index 0) and no duplicates created!")

    # Cleanup test videos
    db.query(Video).filter(Video.user_id == user.id).delete()
    db.commit()
    db.close()
    print("\nALL DUPLICATE PREVENTION VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_duplicates_flow()
