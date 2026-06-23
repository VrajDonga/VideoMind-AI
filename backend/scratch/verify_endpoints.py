import os
import sys

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from database.config import SessionLocal
from database.models import User, Video, VideoChunk
from utils.security import generate_session_token
from vector_store.vector_store import VectorStoreManager

def test_history_flow():
    # 1. Fetch user and token
    db = SessionLocal()
    user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
    if not user:
        print("ERROR: Test user not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Query DB count directly
    db_count = db.query(Video).filter(Video.user_id == user.id).count()
    print(f"Direct DB Count: {db_count} videos")
    
    # 3. Call GET /api/history using TestClient
    client = TestClient(app)
    response = client.get("/api/history", headers=headers)
    if response.status_code != 200:
        print(f"ERROR: GET /api/history returned status code {response.status_code}")
        print(response.text)
        sys.exit(1)
        
    history_data = response.json()
    print(f"GET /api/history count: {len(history_data)} items")
    
    # Verify count matches
    assert len(history_data) == db_count, f"Count mismatch: DB count {db_count} vs API count {len(history_data)}"
    print("[OK] Verification: GET /api/history count equals database count.")
    
    # Verify fields are present
    required_fields = ["id", "title", "channel_name", "thumbnail", "status", "created_at", "published_date", "duration", "url"]
    for field in required_fields:
        assert field in history_data[0], f"Missing required field in response: {field}"
    print("[OK] Verification: All required fields are present in response items.")
    
    # Verify descending creation date order
    created_ats = [item["created_at"] for item in history_data]
    sorted_created_ats = sorted(created_ats, reverse=True)
    assert created_ats == sorted_created_ats, "Sorting mismatch: Newest processed video is NOT first."
    print("[OK] Verification: Videos are returned ordered by created_at DESC.")
    
    # 4. Perform a Delete on the oldest video (to keep the latest ones for UI testing)
    oldest_video = history_data[-1]
    video_id = oldest_video["id"]
    video_title = oldest_video["title"]
    print(f"Deleting oldest video: ID={video_id}, Title='{video_title}'")
    
    # Check if chunks existed before delete
    chunk_count_before = db.query(VideoChunk).filter(VideoChunk.video_id == video_id).count()
    print(f"Chunks for this video before delete: {chunk_count_before}")
    
    del_response = client.delete(f"/api/history/{video_id}", headers=headers)
    if del_response.status_code != 200:
        print(f"ERROR: DELETE /api/history/{video_id} returned status code {del_response.status_code}")
        print(del_response.text)
        sys.exit(1)
        
    print(f"DELETE response: {del_response.json()}")
    
    # Verify database count after delete
    db_count_after = db.query(Video).filter(Video.user_id == user.id).count()
    print(f"Direct DB Count after delete: {db_count_after} videos")
    assert db_count_after == db_count - 1, f"Count mismatch: expected {db_count - 1} videos, got {db_count_after}"
    print("[OK] Verification: Database record successfully removed.")
    
    # Verify chunks deleted
    chunk_count_after = db.query(VideoChunk).filter(VideoChunk.video_id == video_id).count()
    assert chunk_count_after == 0, f"Expected 0 chunks remaining, found {chunk_count_after}"
    print("[OK] Verification: Chunks deleted successfully (PostgreSQL CASCADE).")
    
    # Verify vectors deleted from FAISS
    faiss_meta = VectorStoreManager._metadata
    has_vector = any(item["video_id"] == str(video_id) for item in faiss_meta)
    assert not has_vector, "FAISS metadata still contains deleted video ID."
    print("[OK] Verification: Vector entries removed from FAISS index metadata.")
    
    # 5. Call GET /api/history again and confirm it returned 3 videos
    response2 = client.get("/api/history", headers=headers)
    assert len(response2.json()) == db_count - 1
    print("[OK] Verification: GET /api/history count updated correctly.")
    
    print("\nALL VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_history_flow()
