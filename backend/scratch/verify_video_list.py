import os
import sys

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from database.config import SessionLocal
from database.models import User, Video
from utils.security import generate_session_token

def verify():
    db = SessionLocal()
    users = db.query(User).all()
    client = TestClient(app)
    
    for user in users:
        print(f"\nUser: {user.email}")
        db_count = db.query(Video).filter(Video.user_id == user.id).count()
        print(f"  Videos in DB: {db_count}")
        
        token = generate_session_token(user.email)
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test /api/video/list
        res_list = client.get("/api/video/list", headers=headers)
        if res_list.status_code == 200:
            data_list = res_list.json()
            print(f"  /api/video/list returns {len(data_list)} videos")
            for idx, item in enumerate(data_list):
                print(f"    {idx+1}. ID: {item.get('id')}, Title: {item.get('title')}")
        else:
            print(f"  /api/video/list returned status code {res_list.status_code}")
            
        # Test /api/history
        res_hist = client.get("/api/history", headers=headers)
        if res_hist.status_code == 200:
            data_hist = res_hist.json()
            print(f"  /api/history returns {len(data_hist)} videos")
            for idx, item in enumerate(data_hist):
                print(f"    {idx+1}. ID: {item.get('id')}, Title: {item.get('title')}")
        else:
            print(f"  /api/history returned status code {res_hist.status_code}")
            
    db.close()

if __name__ == "__main__":
    verify()
