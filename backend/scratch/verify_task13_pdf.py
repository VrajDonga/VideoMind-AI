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

def test_task13_pdf_export():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "tester@example.com").first()
    if not user:
        print("ERROR: Test user tester@example.com not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)
    
    # Identify video with summary and video without summary
    video_with_summary = db.query(Video).filter(
        Video.summary != None
    ).first()
    
    video_without_summary = db.query(Video).filter(
        Video.summary == None
    ).first()
    
    if not video_with_summary:
        print("ERROR: Could not find any video with summary in DB to test.")
        sys.exit(1)
    if not video_without_summary:
        print("WARNING: Could not find a video without summary in DB. We will create a dummy one for testing.")
        # Create a dummy video without summary
        video_without_summary = Video(
            id=uuid.uuid4(),
            user_id=user.id,
            url="https://www.youtube.com/watch?v=no_summary_test_t13",
            title="Test No Summary Video Task 13",
            channel_name="Test Channel",
            status="completed",
            summary=None
        )
        db.add(video_without_summary)
        db.commit()
        db.refresh(video_without_summary)
        
    print(f"Testing with video_with_summary ID: {video_with_summary.id} (Title: '{video_with_summary.title}')")
    print(f"Testing with video_without_summary ID: {video_without_summary.id} (Title: '{video_without_summary.title}')")
    
    # We will test all three alias routes:
    routes = [
        f"/api/video/{video_with_summary.id}/export/pdf",
        f"/api/videos/{video_with_summary.id}/export/pdf",
        f"/videos/{video_with_summary.id}/export/pdf"
    ]
    
    for route in routes:
        print(f"\n--- Testing PDF Export Route: {route} ---")
        res = client.get(route, headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        # Check Content-Type
        content_type = res.headers.get("content-type")
        assert content_type == "application/pdf", f"Expected application/pdf, got {content_type}"
        print("  [OK] Content-Type is correct.")
        
        # Check Content-Disposition
        content_disp = res.headers.get("content-disposition")
        assert content_disp is not None, "Content-Disposition header missing."
        assert "attachment" in content_disp, f"Expected attachment, got {content_disp}"
        assert "filename=VideoMind_Report_" in content_disp, f"Expected filename to start with VideoMind_Report_, got {content_disp}"
        print(f"  [OK] Content-Disposition: {content_disp}")
        
        # Verify magic PDF bytes
        content = res.content
        assert len(content) > 0, "PDF content is empty"
        assert content.startswith(b"%PDF"), f"PDF content does not start with %PDF magic bytes, starts with {content[:10]}"
        print(f"  [OK] PDF binary content validated (starts with %PDF, size: {len(content)} bytes).")
        
    # Test 404 Not Found for non-existent video ID
    print("\n--- Testing 404 Not Found ---")
    random_id = uuid.uuid4()
    res_404 = client.get(f"/api/video/{random_id}/export/pdf", headers=headers)
    assert res_404.status_code == 404, f"Expected 404, got {res_404.status_code}"
    print("[OK] 404 Not Found returned correctly for missing video.")
    
    # Test 400 Bad Request for video without summary
    print("\n--- Testing 400 Bad Request (No Summary) ---")
    res_400 = client.get(f"/api/video/{video_without_summary.id}/export/pdf", headers=headers)
    assert res_400.status_code == 400, f"Expected 400, got {res_400.status_code}"
    print("[OK] 400 Bad Request returned correctly for video without summary.")
    
    db.close()
    print("\nALL TASK 13 PDF EXPORT ENDPOINTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    test_task13_pdf_export()
