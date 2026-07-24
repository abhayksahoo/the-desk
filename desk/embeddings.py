"""Generates embedding vectors via Gemini's batchEmbedContents.

embed_items() batches headlines the same way classifier.py does (config.
CLASSIFY_CHUNK_SIZE per call), so this adds one Gemini call per existing
classification chunk -- not one call per headline. output_dimensionality is passed
explicitly on every request to match the 768-dim "briefs.embedding" column (Gemini's
embedding models default to 3072-dim output).

task_type differs between the two callers, matching Gemini's asymmetric-retrieval
design: embed_items() uses RETRIEVAL_DOCUMENT for headlines being stored for later
search; embed_query() uses RETRIEVAL_QUERY for a user's question searching against
them. Using the wrong one for either side measurably hurts retrieval quality, even
though both still produce a 768-dim vector without erroring.
"""

import logging
import time

import requests

from . import config

logger = logging.getLogger(__name__)

EMBED_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"


def _build_request(model, text, task_type):
    return {
        "model": f"models/{model}",
        "content": {"parts": [{"text": text}]},
        "output_dimensionality": config.EMBEDDING_DIMENSIONS,
        "task_type": task_type,
    }


def _call_batch_embed(texts, task_type):
    last_error = None
    for model in config.EMBEDDING_MODEL_FALLBACKS:
        url = EMBED_URL_TEMPLATE.format(model=model)
        payload = {"requests": [_build_request(model, text, task_type) for text in texts]}
        try:
            response = requests.post(url, params={"key": config.GEMINI_API_KEY}, json=payload, timeout=60)
            if response.status_code == 429 or response.status_code >= 500:
                last_error = f"{model} returned {response.status_code}: {response.text[:200]}"
                logger.warning("Embedding model %s unavailable, trying next fallback", model)
                continue
            response.raise_for_status()
            data = response.json()
            return [item["values"] for item in data["embeddings"]], model
        except (requests.RequestException, KeyError, IndexError) as exc:
            last_error = f"{model} failed: {exc}"
            logger.warning("Embedding model %s errored (%s), trying next fallback", model, exc)
            continue
    raise RuntimeError(f"All embedding model fallbacks failed. Last error: {last_error}")


def embed_items(items):
    embedded = []
    for start in range(0, len(items), config.CLASSIFY_CHUNK_SIZE):
        chunk = items[start : start + config.CLASSIFY_CHUNK_SIZE]
        headlines = [item["Headline"] for item in chunk]
        vectors, model_used = _call_batch_embed(headlines, task_type="RETRIEVAL_DOCUMENT")
        logger.info("Embedded %d headlines with %s", len(chunk), model_used)
        for item, vector in zip(chunk, vectors):
            embedded.append({**item, "Embedding": vector})
        time.sleep(1)
    return embedded


def embed_query(text):
    """Embeds a single piece of text (e.g. a user's question) for searching against
    embed_items()'s output. Same call, different task_type -- see module docstring."""
    vectors, _ = _call_batch_embed([text], task_type="RETRIEVAL_QUERY")
    return vectors[0]
