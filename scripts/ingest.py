"""
Run this script once (or whenever project files/DB change) to index everything into ChromaDB.

Usage:
    python -m scripts.ingest
"""
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

from app.core.config import get_settings
from app.ingestion.chunker import chunk_text
from app.ingestion.db_loader import get_all_table_schemas
from app.ingestion.file_loader import load_all_files
from app.retrieval.vector_store import add_documents, collection_count


def run():
    s = get_settings()
    all_docs = []

    # --- Files ---
    logger.info(f"Loading files from: {s.project_data_dir}")
    file_docs = load_all_files(s.project_data_dir)

    for doc in file_docs:
        for idx, chunk in enumerate(chunk_text(doc["text"])):
            all_docs.append({
                "text": chunk,
                "source": doc["source"],
                "type": doc["type"],
                "filename": doc["filename"],
                "chunk_index": str(idx),
            })

    logger.info(f"File chunks ready: {len(all_docs)}")

    # --- DB schemas ---
    logger.info("Loading MySQL table schemas...")
    for schema in get_all_table_schemas():
        all_docs.append({
            "text": schema["text"],
            "source": f"mysql://{schema['table_name']}",
            "type": "db_schema",
            "table_name": schema["table_name"],
        })

    logger.info(f"Total documents to index: {len(all_docs)}")

    if not all_docs:
        logger.warning("Nothing to index. Add files to data/project/ or check DB connection.")
        return

    add_documents(all_docs)
    logger.info(f"Ingestion complete. Total chunks in ChromaDB: {collection_count()}")


if __name__ == "__main__":
    run()
