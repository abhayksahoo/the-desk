import logging
import re
import time

import requests

from . import config

logger = logging.getLogger(__name__)

GEMINI_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

PROMPT_TEMPLATE = """You are a financial markets analyst. For each numbered headline below, classify it.

Respond in PLAIN TEXT ONLY:
- Do NOT use JSON.
- Do NOT use markdown, code fences, backticks, or bullet points.
- Respond with exactly one block per headline, in this exact format, and nothing else:

ITEM <number>
ASSET_CLASS: <one of equities, bonds, gold, currency>
MARKET_RELEVANCE: <one or two plain sentences on why this headline matters to that asset class>

Asset class must always be exactly one of: equities, bonds, gold, currency. Pick the closest match even if the link is indirect (e.g. geopolitical risk headlines are usually "gold" or "currency").

Headlines:
{headlines}
"""

ITEM_BLOCK_RE = re.compile(
    r"ITEM\s+(\d+)\s*\n"
    r"ASSET_CLASS:\s*(.+?)\s*\n"
    r"MARKET_RELEVANCE:\s*(.+?)(?=\nITEM\s+\d+\b|\Z)",
    re.IGNORECASE | re.DOTALL,
)


def _build_prompt(items):
    headlines = "\n".join(f"{i + 1}. {item['Headline']}" for i, item in enumerate(items))
    return PROMPT_TEMPLATE.format(headlines=headlines)


def _call_gemini(prompt):
    last_error = None
    for model in config.GEMINI_MODEL_FALLBACKS:
        url = GEMINI_URL_TEMPLATE.format(model=model)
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


def _parse_response(text, items):
    parsed_by_index = {}
    for match in ITEM_BLOCK_RE.finditer(text):
        index = int(match.group(1)) - 1
        asset_class = match.group(2).strip().lower()
        relevance = " ".join(match.group(3).strip().splitlines()).strip()
        if asset_class not in config.ASSET_CLASSES:
            fallback = next((a for a in config.ASSET_CLASSES if a in asset_class), None)
            if fallback is None:
                logger.warning("Unrecognized asset class %r for item %d, defaulting to equities", asset_class, index)
                fallback = "equities"
            asset_class = fallback
        parsed_by_index[index] = (asset_class, relevance)

    classified = []
    for i, item in enumerate(items):
        if i not in parsed_by_index:
            logger.warning("No classification returned for headline: %s", item["Headline"])
            asset_class, relevance = "equities", ""
        else:
            asset_class, relevance = parsed_by_index[i]
        classified.append({**item, "Asset Class": asset_class, "Market Relevance": relevance})
    return classified


def classify_items(items):
    classified = []
    for start in range(0, len(items), config.CLASSIFY_CHUNK_SIZE):
        chunk = items[start : start + config.CLASSIFY_CHUNK_SIZE]
        text, model_used = _call_gemini(_build_prompt(chunk))
        logger.info("Classified %d headlines with %s", len(chunk), model_used)
        classified.extend(_parse_response(text, chunk))
        time.sleep(1)
    return classified
