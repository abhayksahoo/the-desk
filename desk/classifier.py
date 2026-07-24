import logging
import re
import time

from . import config, gemini_client

logger = logging.getLogger(__name__)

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
        text, model_used = gemini_client.call_generate_content(_build_prompt(chunk))
        logger.info("Classified %d headlines with %s", len(chunk), model_used)
        classified.extend(_parse_response(text, chunk))
        time.sleep(1)
    return classified
