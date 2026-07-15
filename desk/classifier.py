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


# Maps Gemini's (lowercase) output onto the exact casing of Airtable's select options.
_ASSET_CLASS_BY_LOWER = {a.lower(): a for a in config.ASSET_CLASSES}
_DEFAULT_ASSET_CLASS = config.ASSET_CLASSES[0]


def _normalize_asset_class(raw, index):
    lowered = raw.strip().lower()
    if lowered in _ASSET_CLASS_BY_LOWER:
        return _ASSET_CLASS_BY_LOWER[lowered]
    fallback = next((v for k, v in _ASSET_CLASS_BY_LOWER.items() if k in lowered), None)
    if fallback is None:
        logger.warning(
            "Unrecognized asset class %r for item %d, defaulting to %s", raw, index, _DEFAULT_ASSET_CLASS
        )
        return _DEFAULT_ASSET_CLASS
    return fallback


def _parse_response(text, items):
    parsed_by_index = {}
    for match in ITEM_BLOCK_RE.finditer(text):
        index = int(match.group(1)) - 1
        asset_class = _normalize_asset_class(match.group(2), index)
        relevance = " ".join(match.group(3).strip().splitlines()).strip()
        parsed_by_index[index] = (asset_class, relevance)

    classified = []
    for i, item in enumerate(items):
        if i not in parsed_by_index:
            logger.warning("No classification returned for headline: %s", item["Headline"])
            asset_class, relevance = _DEFAULT_ASSET_CLASS, ""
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
