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


SEARCH_MATCH_FUNCTION = "match_briefs"


def _from_search_row(row):
    # match_briefs() doesn't select "embedding" back out, so only map the columns
    # actually present, then add "id" and the search-specific "similarity" score.
    mapped = {field: row[column] for field, column in COLUMN_MAP.items() if column in row}
    mapped["id"] = row["id"]
    mapped["Similarity"] = row["similarity"]
    return mapped


def search_similar(embedding, limit=5):
    """Runs match_briefs() (pgvector cosine-distance search, see
    desk/migrations/002_match_briefs_function.sql) and returns the top `limit`
    closest rows, shaped like the rest of this module's Title Case output."""
    response = _client.rpc(SEARCH_MATCH_FUNCTION, {"query_embedding": embedding, "match_count": limit}).execute()
    return [_from_search_row(row) for row in response.data]
