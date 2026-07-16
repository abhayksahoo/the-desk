"""GET /brief runs the Rung 3 pipeline end to end and returns the result as JSON: it
fetches this run's headlines from the 6 RSS feeds (desk.feeds), classifies each one's
asset class and market relevance via Gemini (desk.classifier), writes the results to
Airtable (desk.airtable_client), and returns the exact rows Airtable saved — including
each row's Airtable record id — so a caller never has to open Airtable to see the result.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import airtable_client, classifier, feeds

app = FastAPI(title="The Desk — Rung 3 API")

# Wide open for local dev: the frontend may be opened directly as a file://
# page or served from any localhost port, and there's no user data or auth
# involved in reading a public news brief.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/brief")
def get_brief():
    items = feeds.fetch_all()
    classified = classifier.classify_items(items)
    saved = airtable_client.create_records(classified)
    rows = [{"id": record["id"], **record["fields"]} for record in saved]
    return {"count": len(rows), "rows": rows}
