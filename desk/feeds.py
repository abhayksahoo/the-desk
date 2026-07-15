import time

import feedparser

from . import config


def _extract_date(entry):
    parsed_time = entry.get("published_parsed")
    if parsed_time:
        return time.strftime("%Y-%m-%d", parsed_time)
    return entry.get("published", "")


def fetch_category_items(category, url, limit):
    parsed = feedparser.parse(url)
    items = []
    for entry in parsed.entries[:limit]:
        items.append(
            {
                "Headline": entry.get("title", "").strip(),
                "Category": category,
                "Source Link": entry.get("link", "").strip(),
                "Date": _extract_date(entry),
            }
        )
    return items


def fetch_all():
    all_items = []
    for category, url in config.FEEDS.items():
        all_items.extend(fetch_category_items(category, url, config.ITEMS_PER_FEED))
    return all_items
