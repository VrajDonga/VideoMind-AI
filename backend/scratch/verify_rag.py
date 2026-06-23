import os
import sys
import asyncio
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from database.config import DATABASE_URL, SessionLocal
from database.models import User, Video, VideoChunk
from api.video import process_video, search_video_transcript
from api.models import ProcessVideoRequest
from vector_store.vector_store import VectorStoreManager

async def main():
    print("Starting RAG Foundation Verification...")
    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()

    try:
        # 1. Fetch or create a test user
        user = db.query(User).first()
        if not user:
            print("No users found in database. Creating a test user...")
            import uuid
            user = User(id=uuid.uuid4(), email="test@videomind.ai", username="testuser", is_active=True)
            db.add(user)
            db.commit()
            db.refresh(user)

        print(f"Using User: ID={user.id}, Username={user.username}")

        # 2. Setup Vector Store Manager
        print("Initializing VectorStoreManager...")
        VectorStoreManager.initialize(SessionLocal)

        # 3. Define the test YouTube video ID and clean up old records for a fresh run
        video_id = "1a5nyrMtRsk"  # A short video ID (Ranveer Singh title track)
        url = f"https://www.youtube.com/watch?v={video_id}"

        # Clean existing video record to force a fresh process
        existing = db.query(Video).filter(Video.user_id == user.id, Video.url.like(f"%{video_id}%")).all()
        for record in existing:
            print(f"Cleaning existing video record: {record.id}")
            # This should cascade delete chunks because of cascade="all, delete-orphan"
            db.delete(record)
            # Also remove vectors from FAISS
            VectorStoreManager.remove_video_vectors(str(record.id))
        db.commit()

        # Monkeypatch fetch_youtube_transcript and generate_video_summary in api.video
        import api.video
        def mock_fetch_transcript(vid_id):
            print(f"[MOCK] fetch_youtube_transcript returning mock transcript for {vid_id} to bypass YouTube.")
            return (
                "Ranveer Singh is featured in the Dhurandhar title track. "
                "This song is composed by Shashwat Sachdev and features vocals by Hanumankind and Jasmine Sandlas. "
                "The director of the film is Aditya Dhar. It is an energetic track with strong beats. "
                "The lyrics of Dhurandhar are very inspiring. It represents the spirit of being unbeatable. "
                "This is a sample transcript generated to test the RAG pipeline. "
                "Semantic retrieval should be able to fetch these sentences when queried about Ranveer Singh or Hanumankind."
            )
        def mock_generate_summary(transcript):
            print("[MOCK] generate_video_summary returning mock summary to bypass Gemini timeout.")
            return {
                "quick": ["Ranveer Singh title track Dhurandhar is energetic.", "Composed by Shashwat Sachdev.", "Features Hanumankind and Jasmine Sandlas.", "Directed by Aditya Dhar.", "Sample transcript used for RAG verification."],
                "detailed": [
                    {"title": "Section 1: Introduction", "desc": "Introduction to Dhurandhar title track featuring Ranveer Singh."},
                    {"title": "Section 2: Discussion", "desc": "Core theme discussion on the inspiring lyrics and beats of the song."},
                    {"title": "Section 3: Conclusion", "desc": "Verification summary of the RAG pipeline flow."}
                ],
                "executive": "This is a mock executive summary for the Ranveer Singh track Dhurandhar used for testing."
            }
        api.video.fetch_youtube_transcript = mock_fetch_transcript
        api.video.generate_video_summary = mock_generate_summary

        # 4. Trigger video processing (will download audio, transcribe, chunk, embed, and index)
        payload = ProcessVideoRequest(url=url, reprocess=False)
        print("Invoking process_video directly...")
        video_record = await process_video(payload, db, user)
        print(f"Processing finished. Video Status: {video_record.status}")

        # Refresh video record
        db.refresh(video_record)
        assert video_record.status == "completed", f"Video processing failed. Status: {video_record.status}"

        # 5. SQL Verification 1: SELECT COUNT(*) FROM video_chunks
        sql_count = text("SELECT COUNT(*) FROM video_chunks WHERE video_id = :vid_id")
        count_res = db.execute(sql_count, {"vid_id": video_record.id}).scalar()
        print(f"\n[SQL Verification 1] SELECT COUNT(*) FROM video_chunks; -> {count_res}")
        assert count_res > 0, "Verification Failed: COUNT(*) is 0!"

        # 6. SQL Verification 2: SELECT chunk_index, LEFT(chunk_text, 200) FROM video_chunks
        sql_chunks = text("SELECT chunk_index, LEFT(chunk_text, 200) FROM video_chunks WHERE video_id = :vid_id LIMIT 5")
        chunks_res = db.execute(sql_chunks, {"vid_id": video_record.id}).fetchall()
        print("\n[SQL Verification 2] SELECT chunk_index, LEFT(chunk_text, 200) FROM video_chunks LIMIT 5;")
        for row in chunks_res:
            print(f"  Chunk {row[0]}: {row[1]}...")

        # 7. Check embedding fields are populated
        emb_check = db.query(VideoChunk).filter(VideoChunk.video_id == video_record.id).first()
        assert emb_check is not None, "No chunks returned via ORM query"
        assert emb_check.embedding is not None, "Embedding column is None!"
        assert len(emb_check.embedding) == 768, f"Expected 768 dimensions, got {len(emb_check.embedding)}"
        print(f"\nSuccessfully verified DB embedding dimension: {len(emb_check.embedding)}")

        # 8. Check FAISS vector count
        print(f"FAISS index loaded vectors count: {VectorStoreManager._index.ntotal}")
        assert VectorStoreManager._index.ntotal >= count_res, "FAISS vector count is less than database chunk count"

        # 9. Test Semantic search retrieval
        # Let's search for keywords present in the Ranveer Singh track like "dhurandhar" or "song"
        search_query = "dhurandhar track"
        print(f"\nTesting Semantic Search endpoint with query: '{search_query}'")
        search_results = await search_video_transcript(
            video_id=video_record.id,
            q=search_query,
            limit=3,
            db=db,
            current_user=user
        )

        print(f"Search returned {len(search_results)} results:")
        for idx, result in enumerate(search_results):
            print(f"  Result {idx + 1}:")
            print(f"    Chunk Index: {result['chunk_index']}")
            print(f"    Similarity Score: {result['score']:.4f}")
            print(f"    Text Preview: {result['chunk_text'][:150]}...")
            assert result['chunk_text'] is not None

        assert len(search_results) > 0, "No search results returned!"
        print("\nVERIFICATION SUCCESSFUL: ALL CHECKS PASSED!")

    except Exception as e:
        print("\nERROR occurred during verification:")
        import traceback
        traceback.print_exc()
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
