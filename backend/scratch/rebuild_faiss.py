import os
import sys

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.config import SessionLocal
from vector_store.vector_store import VectorStoreManager

print("Rebuilding FAISS index from DB...")
VectorStoreManager.rebuild_from_db(SessionLocal)
print("Done! Total vectors in FAISS:", VectorStoreManager._index.ntotal if VectorStoreManager._index else 0)
