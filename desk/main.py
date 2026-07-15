import logging

from . import airtable_client, classifier, config, feeds

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("the_desk_pipeline")


def run():
    logger.info("Fetching RSS feeds...")
    items = feeds.fetch_all()
    logger.info("Fetched %d headlines across %d feeds", len(items), len(config.FEEDS))

    logger.info("Classifying with Gemini...")
    classified = classifier.classify_items(items)
    logger.info("Classified %d headlines", len(classified))

    logger.info("Writing to Airtable...")
    written = airtable_client.write_items(classified)
    logger.info("Wrote %d rows to Airtable table '%s'", written, config.AIRTABLE_TABLE_NAME)


if __name__ == "__main__":
    run()
