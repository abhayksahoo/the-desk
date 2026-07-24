from supabase import create_client

from . import config

TABLE_NAME = "briefs"

# Translates between the pipeline's existing Title Case field names
# (unchanged since Day 3) and the "briefs" table's snake_case columns.
COLUMN_MAP = {
    "Headline": "headline",
    "Category": "category",
    "Asset Class": "asset_class",
    "Source Link": "source_link",
    "Market Relevance": "market_relevance",
    "Date": "date",
    "Embedding": "embedding",
}

_client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)


def _to_row(item):
    return {column: item[field] for field, column in COLUMN_MAP.items()}


def _from_row(row):
    mapped = {field: row[column] for field, column in COLUMN_MAP.items()}
    mapped["id"] = row["id"]
    return mapped


def create_records(items):
    """Like airtable_client.create_records: writes items and returns the saved rows (id + fields)."""
    rows = [_to_row(item) for item in items]
    response = _client.table(TABLE_NAME).insert(rows).execute()
    return [_from_row(row) for row in response.data]


def write_items(items):
    """Like airtable_client.write_items: writes items, returns how many rows were written."""
    return len(create_records(items))
