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
from sqlalchemy import func
from utils.security import generate_session_token

def test_analytics():
    # 1. Fetch user and token
    db = SessionLocal()
    user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
    if not user:
        print("ERROR: Test user not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Query DB values directly for the user
    db_videos = db.query(Video).filter(Video.user_id == user.id).count()
    db_chunks = db.query(VideoChunk).join(Video, Video.id == VideoChunk.video_id).filter(Video.user_id == user.id).count()
    db_chars = db.query(func.sum(func.length(Video.transcript))).filter(Video.user_id == user.id, Video.transcript.isnot(None)).scalar() or 0
    completed = db.query(Video).filter(Video.user_id == user.id, Video.status == "completed").count()
    expected_success_rate = (completed / db_videos * 100) if db_videos > 0 else 0
    
    print(f"Direct DB queries: videos={db_videos}, chunks={db_chunks}, characters={db_chars}, success_rate={expected_success_rate}")
    
    # 3. Call GET /api/analytics
    client = TestClient(app)
    response = client.get("/api/analytics", headers=headers)
    if response.status_code != 200:
        print(f"ERROR: GET /api/analytics returned status code {response.status_code}")
        print(response.text)
        sys.exit(1)
        
    analytics = response.json()
    print(f"API response: {analytics}")
    
    # Assert values match
    assert analytics["total_videos"] == db_videos, f"Videos mismatch: API {analytics['total_videos']} vs DB {db_videos}"
    print("[OK] Verification: Analytics total videos matches database count.")
    
    assert analytics["total_chunks"] == db_chunks, f"Chunks mismatch: API {analytics['total_chunks']} vs DB {db_chunks}"
    print("[OK] Verification: Analytics total chunks matches database count.")
    
    assert analytics["transcript_characters"] == db_chars, f"Characters mismatch: API {analytics['transcript_characters']} vs DB {db_chars}"
    print("[OK] Verification: Analytics transcript characters matches database length sum.")
    
    assert abs(analytics["success_rate"] - expected_success_rate) < 1e-5, f"Success rate mismatch: API {analytics['success_rate']} vs DB {expected_success_rate}"
    print("[OK] Verification: Analytics success rate matches success/total ratio.")
    
    # Check fields exist in channels & recent activity
    assert "channels" in analytics
    assert "recent_activity" in analytics
    print("[OK] Verification: Channel distribution and recent activity fields are present.")
    
    print("\nALL ANALYTICS VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_analytics()
