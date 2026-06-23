import os
import sys
import uuid

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from database.config import SessionLocal
from database.models import User, Video
from utils.security import generate_session_token

def verify_global_videos():
    db = SessionLocal()
    users = db.query(User).all()
    db_total_count = db.query(Video).count()
    print(f"Total videos in PostgreSQL videos table: {db_total_count}")
    
    if db_total_count == 0:
        print("ERROR: No videos in database to verify.")
        sys.exit(1)
        
    client = TestClient(app)
    
    for user in users:
        print(f"\nVerifying for user: {user.email}")
        token = generate_session_token(user.email)
        headers = {"Authorization": f"Bearer {token}"}
        
        # 1. Test /api/video/list
        res_list = client.get("/api/video/list", headers=headers)
        assert res_list.status_code == 200, f"Failed to fetch video list for {user.email}"
        list_data = res_list.json()
        print(f"  [OK] /api/video/list returned {len(list_data)} videos.")
        assert len(list_data) == db_total_count, f"Count mismatch! DB: {db_total_count}, API: {len(list_data)}"
        
        # 2. Test /api/video (root list)
        res_root = client.get("/api/video", headers=headers)
        assert res_root.status_code == 200, f"Failed to fetch root video list for {user.email}"
        root_data = res_root.json()
        print(f"  [OK] /api/video returned {len(root_data)} videos.")
        assert len(root_data) == db_total_count, f"Count mismatch! DB: {db_total_count}, API: {len(root_data)}"
        
        # 3. Test /api/history
        res_hist = client.get("/api/history", headers=headers)
        assert res_hist.status_code == 200, f"Failed to fetch history list for {user.email}"
        hist_data = res_hist.json()
        print(f"  [OK] /api/history returned {len(hist_data)} videos.")
        assert len(hist_data) == db_total_count, f"Count mismatch! DB: {db_total_count}, API: {len(hist_data)}"
        
        # 4. Test /api/analytics
        res_anal = client.get("/api/analytics", headers=headers)
        assert res_anal.status_code == 200, f"Failed to fetch analytics for {user.email}"
        anal_data = res_anal.json()
        print(f"  [OK] /api/analytics returns total_videos = {anal_data.get('total_videos')}")
        assert anal_data.get("total_videos") == db_total_count, f"Count mismatch in analytics! DB: {db_total_count}, Analytics: {anal_data.get('total_videos')}"
        
        # 5. Pick first video and test details, search, and reports
        if list_data:
            test_video = list_data[0]
            vid_id = test_video["id"]
            vid_url = test_video["url"]
            print(f"  Testing video sub-endpoints for ID: {vid_id}")
            
            # Details
            res_details = client.get(f"/api/video/details?url={encode_uri_component(vid_url)}", headers=headers)
            assert res_details.status_code == 200, f"Failed to get details for URL: {vid_url}"
            assert res_details.json()["id"] == vid_id
            
            # Chat check (ownership bypass)
            if test_video["status"] == "completed":
                # Chat endpoint requires query, we just verify it exists and ownership check passes
                res_chat = client.post(f"/api/video/{vid_id}/chat", headers=headers, json={"question": "hello"})
                # We expect 200 or Gemini configuration error, but not 404/403 access denied
                assert res_chat.status_code in [200, 500, 502, 503, 524], f"Unexpected status code {res_chat.status_code}: {res_chat.text}"
                print(f"  [OK] Chat ownership check passed (status: {res_chat.status_code}).")

    db.close()
    print("\nALL GLOBAL VIDEOS VERIFICATIONS PASSED SUCCESSFULLY!")

def encode_uri_component(s: str) -> str:
    import urllib.parse
    return urllib.parse.quote(s, safe='')

if __name__ == "__main__":
    verify_global_videos()
