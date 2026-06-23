import os
import json
import logging
import numpy as np
import faiss
from sqlalchemy.orm import Session
from database.models import VideoChunk

logger = logging.getLogger(__name__)

VECTOR_STORE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(VECTOR_STORE_DIR, "faiss_index.bin")
METADATA_PATH = os.path.join(VECTOR_STORE_DIR, "metadata.json")
DIMENSION = 768

class VectorStoreManager:
    _index = None
    # List of dictionaries: [{"video_id": str, "chunk_index": int}]
    # The order of items in this list matches the indices of vectors in the FAISS index.
    _metadata = []
    _last_modified = 0.0

    @classmethod
    def _reload_if_needed(cls) -> None:
        """
        Reloads FAISS index and metadata from disk if the files on disk
        have been updated by another process.
        """
        try:
            if not os.path.exists(INDEX_PATH) or not os.path.exists(METADATA_PATH):
                return
            mtime = os.path.getmtime(INDEX_PATH)
            if cls._index is None or cls._metadata is None or not cls._metadata or mtime > cls._last_modified:
                logger.info(f"Reloading FAISS index from disk (mtime changed: {mtime} > {cls._last_modified})...")
                cls._index = faiss.read_index(INDEX_PATH)
                with open(METADATA_PATH, "r") as f:
                    cls._metadata = json.load(f)
                cls._last_modified = mtime
                logger.info(f"Successfully loaded/reloaded FAISS index with {cls._index.ntotal} vectors.")
        except Exception as e:
            logger.error(f"Failed to check/reload FAISS index from disk: {e}", exc_info=True)

    @classmethod
    def initialize(cls, db_session_creator) -> None:
        """
        Initializes the FAISS index.
        First attempts to load from disk. If not present or corrupt, queries the database
        for all existing video chunks with embeddings and rebuilds the index.
        After index initialization, scans and self-heals completed videos missing chunks.
        """
        initialized = False
        if os.path.exists(INDEX_PATH) and os.path.exists(METADATA_PATH):
            try:
                logger.info(f"Loading FAISS index from disk ({INDEX_PATH})...")
                cls._index = faiss.read_index(INDEX_PATH)
                with open(METADATA_PATH, "r") as f:
                    cls._metadata = json.load(f)
                cls._last_modified = os.path.getmtime(INDEX_PATH)
                logger.info(f"Successfully loaded FAISS index with {cls._index.ntotal} vectors.")
                
                # Check for alignment between FAISS index and metadata
                if cls._index.ntotal != len(cls._metadata):
                    logger.warning("FAISS index size does not match metadata size. Rebuilding from database...")
                    cls.rebuild_from_db(db_session_creator)
                initialized = True
            except Exception as e:
                logger.error(f"Failed to load FAISS index from disk, rebuilding: {e}", exc_info=True)

        if not initialized:
            cls.rebuild_from_db(db_session_creator)

        # Run self-healing for completed videos with missing chunks
        try:
            cls.self_heal_missing_chunks(db_session_creator)
        except Exception as e:
            logger.error(f"Error during startup self-healing: {e}", exc_info=True)

    @classmethod
    def self_heal_missing_chunks(cls, db_session_creator) -> None:
        """
        Scans for completed videos in the database that have transcripts but 0 chunks,
        generates their chunks/embeddings, and updates PostgreSQL and FAISS.
        """
        db = db_session_creator()
        try:
            from database.models import Video, VideoChunk
            from database.repositories.video_repo import VideoRepository
            from services.chunking_service import chunk_transcript
            from services.embedding_service import generate_embeddings
            
            video_repo = VideoRepository(db)
            videos = db.query(Video).filter(
                Video.status == "completed",
                Video.transcript.isnot(None),
                Video.transcript != ""
            ).all()
            
            healed_any = False
            for video in videos:
                chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).count()
                if chunk_count == 0:
                    logger.info(f"Self-healing: Video '{video.title}' is completed but has 0 chunks. Generating chunks and embeddings...")
                    print(f"[LOG] Self-healing: Video '{video.title}' is completed but has 0 chunks. Generating chunks and embeddings...", flush=True)
                    
                    chunks_data = chunk_transcript(video.transcript)
                    if chunks_data:
                        chunk_texts = [c["chunk_text"] for c in chunks_data]
                        embeddings = generate_embeddings(chunk_texts)
                        
                        for idx, c in enumerate(chunks_data):
                            c["embedding"] = embeddings[idx]
                            
                        # Save chunks to PostgreSQL
                        video_repo.add_video_chunks(video.id, chunks_data)
                        
                        # Add to FAISS index
                        metadata_list = [{"video_id": str(video.id), "chunk_index": c["chunk_index"]} for c in chunks_data]
                        # add_vectors automatically saves to disk
                        cls.add_vectors(embeddings, metadata_list)
                        healed_any = True
                        print(f"[LOG] Self-healing: Successfully created {len(chunks_data)} chunks and FAISS vectors for '{video.title}'.", flush=True)
            
            if healed_any:
                cls.save()
        except Exception as e:
            logger.error(f"Error during self-healing: {e}", exc_info=True)
            print(f"[ERROR] Self-healing failed: {e}", flush=True)
        finally:
            db.close()

    @classmethod
    def rebuild_from_db(cls, db_session_creator) -> None:
        """
        Queries all existing chunks with embeddings from database and rebuilds FAISS index.
        """
        logger.info("Rebuilding FAISS index from database...")
        cls._index = faiss.IndexFlatIP(DIMENSION)
        cls._metadata = []

        db = db_session_creator()
        try:
            # Query all video chunks that have embeddings, ordered to ensure consistent matching
            chunks = db.query(VideoChunk).filter(VideoChunk.embedding.isnot(None)).order_by(VideoChunk.video_id, VideoChunk.chunk_index).all()
            if chunks:
                embeddings = [ch.embedding for ch in chunks]
                embeddings_np = np.array(embeddings, dtype=np.float32)
                # Normalize embeddings for cosine similarity search
                faiss.normalize_L2(embeddings_np)
                cls._index.add(embeddings_np)
                for ch in chunks:
                    cls._metadata.append({
                        "video_id": str(ch.video_id),
                        "chunk_index": ch.chunk_index
                    })
                cls.save()
                logger.info(f"Successfully rebuilt FAISS index with {cls._index.ntotal} vectors.")
            else:
                logger.info("No video chunks with embeddings found in database. Initialized empty FAISS index.")
                cls.save()
        except Exception as e:
            logger.error(f"Failed to rebuild FAISS index from database: {e}", exc_info=True)
        finally:
            db.close()

    @classmethod
    def save(cls) -> None:
        """Persists the FAISS index and metadata to disk."""
        try:
            os.makedirs(VECTOR_STORE_DIR, exist_ok=True)
            if cls._index is not None:
                faiss.write_index(cls._index, INDEX_PATH)
            with open(METADATA_PATH, "w") as f:
                json.dump(cls._metadata, f)
            if os.path.exists(INDEX_PATH):
                cls._last_modified = os.path.getmtime(INDEX_PATH)
            logger.info("Saved FAISS index and metadata to disk.")
        except Exception as e:
            logger.error(f"Failed to save FAISS index/metadata: {e}", exc_info=True)

    @classmethod
    def add_vectors(cls, embeddings: list[list[float]], metadata_list: list[dict]) -> None:
        """
        Adds multiple vectors and their corresponding metadata to the index.
        Saves changes to disk immediately.
        """
        if not embeddings:
            return

        cls._reload_if_needed()
        if cls._index is None:
            cls._index = faiss.IndexFlatIP(DIMENSION)

        embeddings_np = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(embeddings_np)

        cls._index.add(embeddings_np)
        cls._metadata.extend(metadata_list)
        cls.save()
        logger.info(f"Added {len(embeddings)} vectors. Total count: {cls._index.ntotal}")

    @classmethod
    def remove_video_vectors(cls, video_id: str) -> None:
        """
        Removes all vectors associated with a specific video ID.
        Reconstructs the index in-memory with the remaining vectors and saves.
        """
        if cls._index is None or cls._index.ntotal == 0:
            return

        cls._reload_if_needed()
        video_id = str(video_id)
        # Find which indices we want to keep
        keep_indices = [i for i, meta in enumerate(cls._metadata) if meta["video_id"] != video_id]

        if len(keep_indices) == len(cls._metadata):
            # No vectors found for this video
            return

        if not keep_indices:
            # All vectors were for this video, clear index completely
            cls._index = faiss.IndexFlatIP(DIMENSION)
            cls._metadata = []
            cls.save()
            logger.info(f"Cleared all vectors for video {video_id}. Index is now empty.")
            return

        # Reconstruct remaining vectors in memory
        remaining_vectors = []
        new_metadata = []
        for idx in keep_indices:
            vec = cls._index.reconstruct(idx)
            remaining_vectors.append(vec)
            new_metadata.append(cls._metadata[idx])

        # Build fresh index
        new_index = faiss.IndexFlatIP(DIMENSION)
        new_vectors_np = np.array(remaining_vectors, dtype=np.float32)
        new_index.add(new_vectors_np)

        cls._index = new_index
        cls._metadata = new_metadata
        cls.save()
        logger.info(f"Removed vectors for video {video_id}. Total count now: {cls._index.ntotal}")

    @classmethod
    def search(cls, query_embedding: list[float], k: int = 5, video_id_filter: str | None = None) -> list[dict]:
        """
        Searches the FAISS index for the k closest vectors.
        Filters by video_id if video_id_filter is provided.
        Returns a list of dicts: [{"video_id": str, "chunk_index": int, "score": float}]
        """
        if cls._index is None or cls._index.ntotal == 0:
            return []

        cls._reload_if_needed()
        query_np = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_np)

        # Retrieve more candidates if we are filtering, because some will be filtered out.
        # Max search_k is the total vectors in the index.
        search_k = min(cls._index.ntotal, k * 10 if video_id_filter else k)
        if search_k == 0:
            return []

        distances, indices = cls._index.search(query_np, search_k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue
            meta = cls._metadata[idx]

            # Apply video filter if provided
            if video_id_filter and meta["video_id"] != str(video_id_filter):
                continue

            results.append({
                "video_id": meta["video_id"],
                "chunk_index": meta["chunk_index"],
                "score": float(dist)
            })

            # Stop when we've filled k results
            if len(results) >= k:
                break

        return results
