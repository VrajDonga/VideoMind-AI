import os
import sys
import uuid
import base64
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from database.config import DATABASE_URL, SessionLocal
from database.models import User, Video, Report
from api.reports import export_pdf
from pypdf import PdfReader

async def test_exports():
    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()
    
    try:
        completed_videos = db.query(Video).filter(Video.status == "completed").all()
        print(f"Found {len(completed_videos)} completed videos.")
        
        for idx, video in enumerate(completed_videos):
            safe_title = (video.title or "Untitled").encode('ascii', errors='replace').decode('ascii')
            print(f"\n==========================================")
            print(f"[{idx+1}] Video Title: {safe_title}")
            snippet = repr(video.transcript[:100]) if video.transcript else 'None'
            safe_snippet = snippet.encode('ascii', errors='replace').decode('ascii')
            print(f"    Language/Transcript snippet: {safe_snippet}")
            
            user = db.query(User).filter(User.id == video.user_id).first()
            if not user:
                user = db.query(User).first()
                
            try:
                # Call export_pdf endpoint directly
                response = await export_pdf(video_id=video.id, db=db, current_user=user)
                pdf_data = response.body
                
                # Save PDF to scratch
                pdf_filename = f"video_{video.id}.pdf"
                pdf_path = os.path.join(scratch_dir, pdf_filename)
                with open(pdf_path, "wb") as f:
                    f.write(pdf_data)
                print(f"    Saved PDF to: {pdf_path}")
                
                # Extract text using PdfReader
                reader = PdfReader(pdf_path)
                print("    --- Extracted Text Preview ---")
                text_content = ""
                for page in reader.pages:
                    text_content += page.extract_text() + "\n"
                
                # Print lines containing non-ascii or replace them
                lines = text_content.split("\n")
                printed = 0
                for line in lines:
                    line = line.strip()
                    if line:
                        safe_line = line.encode('ascii', errors='replace').decode('ascii')
                        print(f"    {safe_line}")
                        printed += 1
                        if printed > 10:
                            print("    ...")
                            break
                            
            except Exception as e:
                print(f"    Failed to export/read PDF: {e}")
                import traceback
                traceback.print_exc()
                
    finally:
        db.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_exports())
