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
from database.models import User, Video, Collection, CollectionVideo
from utils.security import generate_session_token

def test_collections_flow():
    # 1. Fetch user and token
    db = SessionLocal()
    user = db.query(User).filter(User.email == "vrajdonga81@gmail.com").first()
    if not user:
        print("ERROR: Test user not found in database.")
        sys.exit(1)
        
    token = generate_session_token(user.email)
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)
    
    # Clean up any existing collections to ensure a clean slate
    db.query(CollectionVideo).filter(CollectionVideo.collection_id.in_(
        db.query(Collection.id).filter(Collection.user_id == user.id)
    )).delete(synchronize_session=False)
    db.query(Collection).filter(Collection.user_id == user.id).delete(synchronize_session=False)
    db.commit()
    
    # 2. GET /api/collections (Should be empty list)
    res = client.get("/api/collections", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 0
    print("[OK] Verification: List collections is empty initially.")
    
    # 3. Create Collection "TED Talks"
    res = client.post("/api/collections", headers=headers, json={
        "name": "TED Talks",
        "description": "Inspiring talks from TED conferences."
    })
    assert res.status_code == 200
    collection = res.json()
    collection_id = collection["id"]
    print(f"Created Collection: {collection}")
    assert collection["name"] == "TED Talks"
    print("[OK] Verification: Collection created successfully.")
    
    # Verify DB directly
    db_collections = db.query(Collection).filter(Collection.user_id == user.id).all()
    assert len(db_collections) >= 1
    assert db_collections[0].name == "TED Talks"
    print("[OK] Verification: Collection exists in PostgreSQL database table.")
    
    # 4. Attempt to create duplicate name collection (Should fail 400)
    res_dup = client.post("/api/collections", headers=headers, json={
        "name": "TED Talks"
    })
    assert res_dup.status_code == 400
    print("[OK] Verification: Duplicate collection name creation is blocked.")
    
    # 5. Insert a dummy video in database for testing
    video_id = uuid.uuid4()
    dummy_video = Video(
        id=video_id,
        user_id=user.id,
        url="https://www.youtube.com/watch?v=5555",
        title="Amy Cuddy TED Talks",
        channel_name="TED",
        status="completed"
    )
    db.add(dummy_video)
    db.commit()
    print(f"Inserted dummy video record: ID={video_id}")
    
    # 6. Add video to collection
    res_add = client.post(f"/api/collections/{collection_id}/videos", headers=headers, json={
        "video_id": str(video_id)
    })
    assert res_add.status_code == 200
    print(f"Add Video Response: {res_add.json()}")
    
    # Verify association table in DB
    db_assocs = db.query(CollectionVideo).filter(CollectionVideo.collection_id == uuid.UUID(collection_id)).all()
    assert len(db_assocs) >= 1
    print("[OK] Verification: Video association row exists in collection_videos table.")
    
    # 7. GET /api/collections/{id} to verify video is linked
    res_details = client.get(f"/api/collections/{collection_id}", headers=headers)
    assert res_details.status_code == 200
    details = res_details.json()
    print(f"Collection Details: {details}")
    assert len(details["videos"]) == 1
    assert details["videos"][0]["id"] == str(video_id)
    print("[OK] Verification: Collection detail returns linked video.")
    
    # 8. GET /api/collections to verify count is updated
    res_list = client.get("/api/collections", headers=headers)
    assert res_list.json()[0]["video_count"] == 1
    print("[OK] Verification: Collection list shows correct video_count (1).")
    
    # 9. Remove video from collection
    res_rem = client.delete(f"/api/collections/{collection_id}/videos/{video_id}", headers=headers)
    assert res_rem.status_code == 200
    print(f"Remove Video Response: {res_rem.json()}")
    
    # Verify association removed in DB
    db_assocs_after = db.query(CollectionVideo).filter(CollectionVideo.collection_id == uuid.UUID(collection_id)).all()
    assert len(db_assocs_after) == 0
    print("[OK] Verification: Video association row removed from collection_videos table.")
    
    # 10. Update/Rename collection to "TED Talks Revised"
    res_upd = client.put(f"/api/collections/{collection_id}", headers=headers, json={
        "name": "TED Talks Revised",
        "description": "Updated description"
    })
    assert res_upd.status_code == 200
    updated = res_upd.json()
    assert updated["name"] == "TED Talks Revised"
    print("[OK] Verification: Collection updated/renamed successfully.")
    
    # 11. Delete Collection
    res_del = client.delete(f"/api/collections/{collection_id}", headers=headers)
    assert res_del.status_code == 200
    
    # Verify DB collection deleted
    col_exists = db.query(Collection).filter(Collection.id == uuid.UUID(collection_id)).first()
    assert col_exists is None
    print("[OK] Verification: Collection deleted from PostgreSQL database.")
    
    # Clean up dummy video
    db.delete(dummy_video)
    db.commit()
    db.close()
    
    print("\nALL COLLECTIONS VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_collections_flow()
