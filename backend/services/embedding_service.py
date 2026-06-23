import os
import httpx
import logging

logger = logging.getLogger(__name__)

def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generates text embeddings for a list of strings using the Gemini API (text-embedding-004).
    Requests are automatically batched to at most 100 items per call.
    """
    if not texts:
        return []

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Cannot generate embeddings: GEMINI_API_KEY environment variable is missing or empty.")

    model = "models/gemini-embedding-001"
    url = f"https://generativelanguage.googleapis.com/v1beta/{model}:batchEmbedContents?key={api_key}"

    embeddings = []
    batch_size = 100

    # Process in batches of 100
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        requests_payload = []
        
        for text in batch_texts:
            requests_payload.append({
                "model": model,
                "content": {
                    "parts": [{"text": text}]
                },
                "outputDimensionality": 768
            })

        payload = {"requests": requests_payload}

        try:
            logger.info(f"Sending batch embed request for {len(batch_texts)} texts (batch start index: {i})...")
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, json=payload)
                if response.status_code != 200:
                    err_msg = f"Gemini Embedding API returned status code {response.status_code}: {response.text}"
                    logger.error(err_msg)
                    if response.status_code == 429:
                        raise ValueError("Daily AI processing limit reached. Please try again later or configure a new Gemini API key.")
                    raise RuntimeError(err_msg)

                data = response.json()
                batch_embeddings = data.get("embeddings", [])
                
                # Check for correct number of embeddings returned
                if len(batch_embeddings) != len(batch_texts):
                    raise ValueError(
                        f"Expected {len(batch_texts)} embeddings, but received {len(batch_embeddings)} from API."
                    )

                for emb in batch_embeddings:
                    embeddings.append(emb["values"])
                    
        except ValueError as ve:
            if "limit reached" in str(ve):
                raise ve
            logger.error(f"Failed to generate embeddings at batch starting {i}: {str(ve)}", exc_info=True)
            raise RuntimeError(f"Embedding generation failed: {str(ve)}") from ve
        except Exception as e:
            logger.error(f"Failed to generate embeddings at batch starting {i}: {str(e)}", exc_info=True)
            raise RuntimeError(f"Embedding generation failed: {str(e)}") from e

    logger.info(f"Successfully generated embeddings for {len(texts)} chunks.")
    return embeddings

def generate_query_embedding(query: str) -> list[float]:
    """
    Generates a single vector embedding for a search query.
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty for embedding generation.")
        
    embeddings = generate_embeddings([query])
    if not embeddings:
        raise ValueError("No embedding returned for query.")
    return embeddings[0]
