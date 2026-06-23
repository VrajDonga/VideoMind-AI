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

def test_reports_endpoints():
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
        Video.user_id == user.id,
        Video.summary != None
    ).first()
    
    video_without_summary = db.query(Video).filter(
        Video.user_id == user.id,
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
            url="https://www.youtube.com/watch?v=no_summary_test",
            title="Test No Summary Video",
            channel_name="Test Channel",
            status="completed",
            summary=None
        )
        db.add(video_without_summary)
        db.commit()
        db.refresh(video_without_summary)
        
    print(f"Testing with video_with_summary ID: {video_with_summary.id} (Title: '{video_with_summary.title}')")
    print(f"Testing with video_without_summary ID: {video_without_summary.id} (Title: '{video_without_summary.title}')")
    
    # 1. Test PDF Export - Success case
    print("\n--- Testing PDF Export (Success Case) ---")
    pdf_url = f"/api/reports/pdf/{video_with_summary.id}"
    res_pdf = client.get(pdf_url, headers=headers)
    assert res_pdf.status_code == 200, f"Expected 200, got {res_pdf.status_code}"
    
    # Check headers
    content_type = res_pdf.headers.get("content-type")
    assert content_type == "application/pdf", f"Expected application/pdf, got {content_type}"
    print("[OK] PDF Content-Type is correct.")
    
    content_disp = res_pdf.headers.get("content-disposition")
    assert content_disp is not None, "Content-Disposition header missing."
    assert "attachment" in content_disp, f"Expected attachment in Content-Disposition, got {content_disp}"
    assert "filename=" in content_disp, f"Expected filename in Content-Disposition, got {content_disp}"
    print(f"[OK] PDF Content-Disposition: {content_disp}")
    
    # Verify binary contents
    content = res_pdf.content
    assert len(content) > 0, "PDF content is empty"
    # PDF files start with %PDF
    assert content.startswith(b"%PDF"), f"PDF content does not start with %PDF magic bytes, starts with {content[:10]}"
    print(f"[OK] PDF binary content validated (%PDF header found, size: {len(content)} bytes).")
    
    # 2. Test DOCX Export - Success case
    print("\n--- Testing DOCX Export (Success Case) ---")
    docx_url = f"/api/reports/docx/{video_with_summary.id}"
    res_docx = client.get(docx_url, headers=headers)
    assert res_docx.status_code == 200, f"Expected 200, got {res_docx.status_code}"
    
    # Check headers
    expected_docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    content_type_docx = res_docx.headers.get("content-type")
    assert content_type_docx == expected_docx_mime, f"Expected {expected_docx_mime}, got {content_type_docx}"
    print("[OK] DOCX Content-Type is correct.")
    
    content_disp_docx = res_docx.headers.get("content-disposition")
    assert content_disp_docx is not None, "Content-Disposition header missing."
    assert "attachment" in content_disp_docx, f"Expected attachment in Content-Disposition, got {content_disp_docx}"
    assert "filename=" in content_disp_docx, f"Expected filename in Content-Disposition, got {content_disp_docx}"
    print(f"[OK] DOCX Content-Disposition: {content_disp_docx}")
    
    # Verify binary contents (DOCX is a zip file, starts with PK\x03\x04)
    content_docx = res_docx.content
    assert len(content_docx) > 0, "DOCX content is empty"
    assert content_docx.startswith(b"PK\x03\x04"), f"DOCX content does not start with ZIP PK header, starts with {content_docx[:10]}"
    print(f"[OK] DOCX binary content validated (ZIP PK header found, size: {len(content_docx)} bytes).")
    
    # 3. Test 404 Not Found for non-existent video ID
    print("\n--- Testing 404 Not Found ---")
    random_id = uuid.uuid4()
    res_404 = client.get(f"/api/reports/pdf/{random_id}", headers=headers)
    assert res_404.status_code == 404, f"Expected 404, got {res_404.status_code}"
    assert res_404.json() == {"error": "Video not found"}, f"Expected video not found error detail, got {res_404.json()}"
    print("[OK] 404 Not Found returned correctly for missing video.")
    
    # 4. Test 400 Bad Request for video without summary
    print("\n--- Testing 400 Bad Request (No Summary) ---")
    res_400 = client.get(f"/api/reports/pdf/{video_without_summary.id}", headers=headers)
    assert res_400.status_code == 400, f"Expected 400, got {res_400.status_code}"
    assert res_400.json() == {"error": "Summary not generated"}, f"Expected summary not generated error, got {res_400.json()}"
    print("[OK] 400 Bad Request returned correctly with key {'error': 'Summary not generated'} for video without summary.")
    
    db.close()
    print("\nALL REPORTS API VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_reports_endpoints()
