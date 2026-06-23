import os
import sys
import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from database.config import DATABASE_URL, SessionLocal
from database.models import User, Video
from api.video import search_knowledge_base, compare_videos_endpoint
from api.models import CompareVideosRequest
from vector_store.vector_store import VectorStoreManager

async def test_search(db, user, query, expected_title_substring):
    print(f"\n--- Testing Semantic Search Query: '{query}' ---")
    results = await search_knowledge_base(
        q=query,
        limit=5,
        db=db,
        current_user=user
    )
    
    print(f"Returned {len(results)} results:")
    found = False
    for idx, r in enumerate(results):
        safe_title = r['video_title'].encode('ascii', errors='replace').decode('ascii')
        safe_excerpt = r['excerpt'][:150].encode('ascii', errors='replace').decode('ascii')
        print(f"  Result {idx + 1}: score={r['score']:.4f} | title='{safe_title}'")
        print(f"    Excerpt: {safe_excerpt}...")
        if expected_title_substring.lower() in r['video_title'].lower():
            found = True
            
    assert found, f"Verification FAILED: Could not find video matching '{expected_title_substring}' for query '{query}'!"
    print(f"SUCCESS: Query '{query}' successfully retrieved '{expected_title_substring}'!")

async def main():
    print("Initializing VectorStoreManager...")
    VectorStoreManager.initialize(SessionLocal)
    
    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()
    
    try:
        # Find active user
        user = db.query(User).filter(User.email == "tester@example.com").first()
        if not user:
            print("ERROR: tester@example.com user not found in database!")
            return
            
        print(f"Using User: {user.email}")
        
        # Verify completed videos
        completed_videos = db.query(Video).filter(Video.status == "completed").all()
        print(f"Total Completed Videos in DB: {len(completed_videos)}")
        for v in completed_videos:
            print(f"  - {v.title} (URL: {v.url})")
            
        assert len(completed_videos) >= 3, f"Expected at least 3 completed videos, got {len(completed_videos)}"
        
        # 1. Query "power pose" -> Must return Amy Cuddy TED
        await test_search(db, user, "power pose", "Amy Cuddy")
        
        # 2. Query "testosterone" -> Must return Amy Cuddy TED
        await test_search(db, user, "testosterone", "Amy Cuddy")
        
        # 3. Query "stress" -> Must return Daniel Levitin TED
        await test_search(db, user, "stress", "Daniel Levitin")
        
        # 4. Query comparison
        print("\n--- Testing Multi-Video Compare ---")
        amy_video = next(v for v in completed_videos if "Amy Cuddy" in v.title)
        daniel_video = next(v for v in completed_videos if "Daniel Levitin" in v.title)
        
        payload = CompareVideosRequest(
            video_urls=[amy_video.url, daniel_video.url],
            question="Compare what these videos say about how body posture and stress management relate to performance and behavior."
        )
        
        print(f"Comparing: '{amy_video.title}' and '{daniel_video.title}'")
        compare_res = await compare_videos_endpoint(
            payload=payload,
            db=db,
            current_user=user
        )
        
        print("\n[Comparison Synthesis Response]:")
        print(compare_res.get("response"))
        print("\nMulti-Video Compare SUCCESS!")
        
        print("\n==============================================")
        print("ALL KNOWLEDGE BASE & SEARCH AUDITS PASSED!")
        print("==============================================")
        
    except Exception as e:
        print("\nERROR occurred during KB verification:")
        import traceback
        traceback.print_exc()
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
