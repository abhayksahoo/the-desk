# The Desk

A market intelligence pipeline.

## Rung 3: Headline classification pipeline

Fetches headlines from 6 RSS feeds (India, Global Geopolitics, US, Japan, Macro,
Indian Markets/Policy), caps each at 10 items, classifies each headline's asset
class (equities / bonds / gold / currency) and market relevance via the Gemini
API, and writes the results to Airtable.

Setup:

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in GEMINI_API_KEY and AIRTABLE_API_KEY
```

Run:

```
python -m desk.main
```
