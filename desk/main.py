import logging

from . import classifier, config, embeddings, feeds, supabase_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("the_desk_pipeline")


def run():
    logger.info("Fetching RSS feeds...")
    items = feeds.fetch_all()
    logger.info("Fetched %d headlines across %d feeds", len(items), len(config.FEEDS))

    logger.info("Classifying with Gemini...")
    classified = classifier.classify_items(items)
    logger.info("Classified %d headlines", len(classified))

    logger.info("Generating embeddings...")
    embedded = embeddings.embed_items(classified)
    logger.info("Embedded %d headlines", len(embedded))

    logger.info("Writing to Supabase...")
    written = supabase_client.write_items(embedded)
    logger.info("Wrote %d rows to Supabase table '%s'", written, supabase_client.TABLE_NAME)


if __name__ == "__main__":
    run()
