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

def test_unicode_pdf_exports():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "tester@example.com").first()
    if not user:
        print("ERROR: Test user tester@example.com not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)
    
    # Query all completed videos
    completed_videos = db.query(Video).filter(Video.status == "completed").all()
    print(f"Found {len(completed_videos)} completed videos in database.")
    
    if not completed_videos:
        print("ERROR: No completed videos to test!")
        sys.exit(1)
        
    for idx, video in enumerate(completed_videos):
        safe_title = video.title.encode('ascii', errors='replace').decode('ascii')
        print(f"\n[{idx+1}/{len(completed_videos)}] Exporting PDF for Video: ID={video.id}, Title='{safe_title}'")
        
        pdf_url = f"/api/reports/pdf/{video.id}"
        res = client.get(pdf_url, headers=headers)
        
        # Check status code
        if res.status_code != 200:
            print(f"ERROR: PDF export failed with status code {res.status_code}")
            try:
                print("Response detail:", res.json())
            except Exception:
                print("Response text:", res.text[:500])
            sys.exit(1)
            
        print(f"[OK] Response status is 200")
        
        # Check Content-Type header
        content_type = res.headers.get("content-type")
        assert content_type == "application/pdf", f"Expected application/pdf, got {content_type}"
        print("[OK] PDF Content-Type header is correct")
        
        # Check Content-Disposition header
        content_disp = res.headers.get("content-disposition")
        assert content_disp is not None, "Content-Disposition header missing."
        assert "attachment" in content_disp, f"Expected attachment, got {content_disp}"
        print(f"[OK] Content-Disposition header: {content_disp}")
        
        # Validate binary content starts with %PDF
        content = res.content
        assert len(content) > 0, "PDF content is empty"
        assert content.startswith(b"%PDF"), f"PDF content does not start with %PDF header, starts with {content[:10]}"
        print(f"[OK] PDF binary content is valid (%PDF header found, size: {len(content)} bytes)")
        
    db.close()
    print("\nALL UNICODE PDF EXPORTS TESTED AND PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_unicode_pdf_exports()
