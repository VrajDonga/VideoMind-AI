import os
import sys

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from database.config import SessionLocal
from database.models import User, Video
from utils.security import generate_session_token

def process_daniel():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "tester@example.com").first()
    if not user:
        user = User(email="tester@example.com", username="tester", is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)
    
    url = "https://www.youtube.com/watch?v=8jPQjjsBbIc"
    print(f"Processing Daniel Levitin video: {url}")
    response = client.post("/api/video/process", json={"url": url, "reprocess": True}, headers=headers)
    print("Status:", response.status_code)
    try:
        print("Response:", response.json())
    except Exception:
        print("Response text:", response.text)
    
    db.close()

if __name__ == "__main__":
    process_daniel()
