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
from database.models import User
from api.video import search_knowledge_base, get_search_filters
from vector_store.vector_store import VectorStoreManager

async def main():
    print("Initializing VectorStoreManager...")
    VectorStoreManager.initialize(SessionLocal)

    engine = create_engine(DATABASE_URL)
    SessionMaker = sessionmaker(bind=engine)
    db = SessionMaker()
    
    try:
        user = db.query(User).filter(User.email == "tester@example.com").first()
        if not user:
            print("ERROR: tester@example.com user not found in database!")
            return
            
        print(f"Using User: {user.email}")
        
        # Test filters retrieval
        filters = await get_search_filters(db=db, current_user=user)
        print("\n--- Available Filters ---")
        print("Channels:", filters.get("channels"))
        print("Topics:", filters.get("topics"))
        print("Collections:", filters.get("collections"))
        
        # Test Case 1: Search 'stress', Channel: TED
        print("\n--- Test Case 1: Search 'stress' with Channel Filter: 'TED' ---")
        results = await search_knowledge_base(
            q="stress",
            limit=5,
            channel="TED",
            db=db,
            current_user=user
        )
        print(f"Got {len(results)} results:")
        for r in results:
            print(f" - {r['video_title']} (Channel: {r['channel_name']})")
            assert r["channel_name"] == "TED", f"Expected TED channel, got {r['channel_name']}"
            
        titles = [r["video_title"].lower() for r in results]
        assert any("amy cuddy" in t for t in titles), "Expected Amy Cuddy in results"
        assert any("daniel levitin" in t for t in titles), "Expected Daniel Levitin in results"
        print("Test Case 1 Passed!")
            
        # Test Case 2: Search 'stress', Channel: Saregama Music
        print("\n--- Test Case 2: Search 'stress' with Channel Filter: 'Saregama Music' ---")
        results = await search_knowledge_base(
            q="stress",
            limit=5,
            channel="Saregama Music",
            db=db,
            current_user=user
        )
        print(f"Got {len(results)} results.")
        assert len(results) == 0, f"Expected 0 results, got {len(results)}"
        print("Test Case 2 Passed!")
        
        # Test Case 3: Search 'power pose', Topic: Psychology
        print("\n--- Test Case 3: Search 'power pose' with Topic Filter: 'Psychology' ---")
        results = await search_knowledge_base(
            q="power pose",
            limit=5,
            topic="Psychology",
            db=db,
            current_user=user
        )
        print(f"Got {len(results)} results:")
        for r in results:
            print(f" - {r['video_title']}")
        titles = [r["video_title"].lower() for r in results]
        assert any("amy cuddy" in t for t in titles), "Expected Amy Cuddy in results"
        print("Test Case 3 Passed!")

        # Test Case 4: Search 'power pose', Topic: Music
        print("\n--- Test Case 4: Search 'power pose' with Topic Filter: 'Music' ---")
        results = await search_knowledge_base(
            q="power pose",
            limit=5,
            topic="Music",
            db=db,
            current_user=user
        )
        print(f"Got {len(results)} results.")
        assert len(results) == 0, f"Expected 0 results, got {len(results)}"
        print("Test Case 4 Passed!")

        # Test Case 5: Search 'stress', Date: Last 30 Days
        print("\n--- Test Case 5: Search 'stress' with Date Filter: 'Last 30 Days' ---")
        results = await search_knowledge_base(
            q="stress",
            limit=5,
            date_range="30days",
            db=db,
            current_user=user
        )
        print(f"Got {len(results)} results:")
        from datetime import datetime, timedelta
        now = datetime.now()
        for r in results:
            print(f" - {r['video_title']}")
            # Retrieve video from DB to verify created_at
            from database.models import Video
            import uuid
            v = db.query(Video).filter(Video.id == uuid.UUID(r["video_id"])).first()
            video_dt = v.created_at.replace(tzinfo=None)
            print(f"   Processed Date: {video_dt}")
            assert now - video_dt <= timedelta(days=30), f"Video processed date is older than 30 days: {video_dt}"
        print("Test Case 5 Passed!")
            
        print("\nALL AUDIT FILTER TEST CASES PASSED SUCCESSFULLY!")
    except Exception as e:
        print(f"\nAssertion or error occurred: {e}")
        import traceback
        traceback.print_exc()
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
