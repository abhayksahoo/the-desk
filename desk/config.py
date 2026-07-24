import os

from dotenv import load_dotenv

load_dotenv()

FEEDS = {
    "India": "https://news.google.com/rss/search?q=India+economy+OR+India+politics&hl=en-IN&gl=IN&ceid=IN:en",
    "Global Geopolitics": "https://news.google.com/rss/search?q=geopolitics+OR+war+OR+conflict+markets&hl=en-US&gl=US&ceid=US:en",
    "US": "https://news.google.com/rss/search?q=US+economy+OR+Federal+Reserve&hl=en-US&gl=US&ceid=US:en",
    "Japan": "https://news.google.com/rss/search?q=Japan+economy+OR+Bank+of+Japan&hl=en-US&gl=US&ceid=US:en",
    "Macro": "https://news.google.com/rss/search?q=inflation+OR+interest+rates+OR+central+bank&hl=en-US&gl=US&ceid=US:en",
    "Indian Markets/Policy": "https://news.google.com/rss/search?q=Nifty+OR+Sensex+OR+RBI+policy&hl=en-IN&gl=IN&ceid=IN:en",
}

ITEMS_PER_FEED = 10
# Must match the exact casing of the "Asset Class" single-select options in Airtable
# (airtable_client.py, kept as reference/fallback) and is used as-is in Supabase's
# "briefs.asset_class" text column for consistency.
ASSET_CLASSES = ["Equities", "Bonds", "Gold", "Currency"]

# Headlines sent to Gemini per request (both classification and embedding
# batches). Kept well under output-token limits so a single overloaded
# response doesn't cost the whole batch.
CLASSIFY_CHUNK_SIZE = 15

# Tried in order; falls through to the next if a model is overloaded/unavailable.
# "-latest" aliases are preferred since Google keeps them pointed at whatever
# model is current, rather than pinning to a specific version that may later
# be retired for new API keys.
GEMINI_MODEL_FALLBACKS = [
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-2.0-flash",
]

# Must match the "briefs.embedding" column's vector(768) dimension in
# desk/migrations/001_create_briefs.sql. Gemini's embedding models default to
# 3072-dim output; this is passed explicitly as output_dimensionality on every
# embed request to scale that down.
EMBEDDING_DIMENSIONS = 768

# Tried in order, same fallback pattern as GEMINI_MODEL_FALLBACKS. Preview
# models are listed last since they're the least stable.
EMBEDDING_MODEL_FALLBACKS = [
    "gemini-embedding-001",
    "gemini-embedding-2",
    "gemini-embedding-2-preview",
]

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

# Kept for airtable_client.py, which stays in the repo as a reference/fallback
# even though the live pipeline now writes to Supabase instead.
AIRTABLE_API_KEY = os.environ["AIRTABLE_API_KEY"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]
AIRTABLE_TABLE_NAME = os.environ["AIRTABLE_TABLE_NAME"]

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
