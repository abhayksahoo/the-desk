import requests

from . import config

BATCH_SIZE = 10  # Airtable's max records per create request

FIELDS = ["Headline", "Category", "Asset Class", "Source Link", "Market Relevance", "Date"]


def _to_record(item):
    return {"fields": {field: item[field] for field in FIELDS}}


def _write_batches(items):
    url = f"https://api.airtable.com/v0/{config.AIRTABLE_BASE_ID}/{config.AIRTABLE_TABLE_NAME}"
    headers = {
        "Authorization": f"Bearer {config.AIRTABLE_API_KEY}",
        "Content-Type": "application/json",
    }

    saved = []
    for start in range(0, len(items), BATCH_SIZE):
        batch = items[start : start + BATCH_SIZE]
        payload = {"records": [_to_record(item) for item in batch]}
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        saved.extend(response.json().get("records", []))
    return saved


def write_items(items):
    return len(_write_batches(items))


def create_records(items):
    """Like write_items, but returns the records Airtable saved (id + fields) instead of just a count."""
    return _write_batches(items)
