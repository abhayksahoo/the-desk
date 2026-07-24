"""The Desk's web server: serves the frontend and runs the pipeline on demand.

GET / serves frontend/index.html. GET /brief runs the Rung 3/5 pipeline end to end and
returns the result as JSON: it fetches this run's headlines from the 6 RSS feeds
(desk.feeds), classifies each one's asset class and market relevance via Gemini
(desk.classifier), generates an embedding per headline via Gemini (desk.embeddings),
writes the results to Supabase (desk.supabase_client), and returns the saved rows
(minus the embedding vector, which the frontend has no use for) so a caller never has
to open Supabase to see the result. GET /ask?question=... answers a question about
what's already stored: embeds the question, retrieves the 5 closest briefs via
pgvector similarity search, and asks Gemini to answer using only that context
(desk.ask). GET /health is a plain liveness check for uptime monitoring.
"""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import ask, classifier, embeddings, feeds, supabase_client

FRONTEND_INDEX = Path(__file__).resolve().parent.parent / "frontend" / "index.html"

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


@app.get("/")
def serve_frontend():
    return FileResponse(FRONTEND_INDEX)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/brief")
def get_brief():
    items = feeds.fetch_all()
    classified = classifier.classify_items(items)
    embedded = embeddings.embed_items(classified)
    saved = supabase_client.create_records(embedded)
    # Drop the 768-float embedding vector before it goes over the wire --
    # the frontend never uses it, and it'd needlessly bloat the response.
    rows = [{k: v for k, v in row.items() if k != "Embedding"} for row in saved]
    return {"count": len(rows), "rows": rows}


@app.get("/ask")
def ask_question(question: str):
    return ask.answer_question(question)


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
