import re
import logging

logger = logging.getLogger(__name__)

def chunk_transcript(transcript: str, target_size: int = 800, overlap: int = 200) -> list[dict]:
    """
    Splits the transcript into chunks targeting `target_size` characters,
    with a target `overlap` of characters. Preserves sentence boundaries
    by parsing at sentence delimiters (. ! ?).
    
    Each chunk is guaranteed to be:
    - Between 500 and 1000 characters when possible (unless a single sentence exceeds 1000 characters).
    - Preserves sentence boundaries.
    - Standardized structure with chunk_index and chunk_text.
    """
    if not transcript or not transcript.strip():
        return []

    # Clean whitespace
    transcript = re.sub(r'\s+', ' ', transcript).strip()

    # Split into sentences using a regex that looks behind for sentence-ending punctuation
    sentences = re.split(r'(?<=[.!?])\s+', transcript)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return []

    chunks = []
    chunk_index = 0
    i = 0
    total_sentences = len(sentences)

    while i < total_sentences:
        current_chunk_sentences = []
        current_len = 0

        # Start building a chunk from sentence i
        j = i
        while j < total_sentences:
            sentence = sentences[j]
            sentence_len = len(sentence)

            # If adding this sentence would push us past 1000 chars AND we already have a solid chunk (>= 500 chars), we stop
            if current_len + sentence_len > 1000 and current_len >= 500:
                break

            current_chunk_sentences.append(sentence)
            # Add len + 1 for space separation
            current_len += sentence_len + (1 if current_len > 0 else 0)
            j += 1

            # If we've reached or exceeded our target size, stop adding sentences
            if current_len >= target_size:
                break

        # If we couldn't add any sentences (e.g. single sentence > 1000 chars), we must add at least the current one
        if not current_chunk_sentences and i < total_sentences:
            current_chunk_sentences.append(sentences[i])
            current_len = len(sentences[i])
            j = i + 1

        chunk_text = " ".join(current_chunk_sentences)
        chunks.append({
            "chunk_text": chunk_text,
            "chunk_index": chunk_index,
            "start_time": None,
            "end_time": None
        })
        chunk_index += 1

        # If we have processed all sentences, we can break
        if j >= total_sentences:
            break

        # Implement overlap by finding how many sentences we need to backtrack from j.
        # We backtrack from j-1 and sum the character lengths until we reach ~overlap characters.
        overlap_len = 0
        next_i = j
        for k in range(j - 1, i, -1):
            sentence_len = len(sentences[k])
            # If adding this sentence to the overlap would exceed the target overlap, stop backtracking
            if overlap_len + sentence_len > overlap:
                break
            overlap_len += sentence_len + 1
            next_i = k

        # Safety check to avoid infinite loops: ensure we always advance by at least 1 sentence
        if next_i >= j:
            next_i = j

        i = next_i

    logger.info(f"Chunked transcript of length {len(transcript)} into {len(chunks)} chunks.")
    return chunks
