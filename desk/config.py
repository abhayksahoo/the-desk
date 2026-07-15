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
ASSET_CLASSES = ["equities", "bonds", "gold", "currency"]

# Headlines sent to Gemini per request. Kept well under output-token limits
# so a single overloaded response doesn't cost the whole batch.
CLASSIFY_CHUNK_SIZE = 15

# Tried in order; falls through to the next if a model is overloaded/unavailable.
GEMINI_MODEL_FALLBACKS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
    "gemini-1.5-flash",
]

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
AIRTABLE_API_KEY = os.environ["AIRTABLE_API_KEY"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]
AIRTABLE_TABLE_NAME = os.environ["AIRTABLE_TABLE_NAME"]
