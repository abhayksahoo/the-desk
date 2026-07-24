"""Shared "call Gemini's generateContent, with model fallback" logic.

Originally lived only inside classifier.py. Pulled out here once /ask needed the exact
same fallback-chain behavior to generate an answer, so there'd be one place that knows
how to call generateContent instead of two copies of the same retry logic.
"""

import logging

import requests

from . import config

logger = logging.getLogger(__name__)

GENERATE_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def call_generate_content(prompt):
    last_error = None
    for model in config.GEMINI_MODEL_FALLBACKS:
        url = GENERATE_URL_TEMPLATE.format(model=model)
        try:
            response = requests.post(
                url,
                params={"key": config.GEMINI_API_KEY},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=60,
            )
            if response.status_code == 429 or response.status_code >= 500:
                last_error = f"{model} returned {response.status_code}: {response.text[:200]}"
                logger.warning("Gemini model %s unavailable, trying next fallback", model)
                continue
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"], model
        except (requests.RequestException, KeyError, IndexError) as exc:
            last_error = f"{model} failed: {exc}"
            logger.warning("Gemini model %s errored (%s), trying next fallback", model, exc)
            continue
    raise RuntimeError(f"All Gemini model fallbacks failed. Last error: {last_error}")
