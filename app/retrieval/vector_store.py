import uuid
import logging
from typing import List, Dict, Optional

import chromadb
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_embed_model: Optional[SentenceTransformer] = None
_client: Optional[chromadb.PersistentClient] = None
_collection = None


def _get_embed_model() -> SentenceTransformer:
    global _embed_model
    if _embed_model is None:
        logger.info("Loading embedding model (all-MiniLM-L6-v2)...")
        _embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embed_model


def _get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        s = get_settings()
        _client = chromadb.PersistentClient(path=s.chroma_persist_dir)
    return _client


def _get_collection():
    global _collection
    if _collection is None:
        s = get_settings()
        _collection = _get_client().get_or_create_collection(
            name=s.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def embed(texts: List[str]) -> List[List[float]]:
    return _get_embed_model().encode(texts, show_progress_bar=False).tolist()


def add_documents(documents: List[Dict[str, str]]):
    """Index a list of dicts each with a 'text' key plus arbitrary metadata."""
    collection = _get_collection()
    batch_size = 100

    for i in range(0, len(documents), batch_size):
        batch = documents[i: i + batch_size]
        texts = [d["text"] for d in batch]
        embeddings = embed(texts)
        ids = [str(uuid.uuid4()) for _ in batch]
        metadatas = [{k: str(v) for k, v in d.items() if k != "text"} for d in batch]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

    logger.info(f"Indexed {len(documents)} chunks into ChromaDB")


def query(
    prompt: str,
    top_k: int = 5,
    doc_type_filter: Optional[str] = None,
) -> List[Dict]:
    """Return top-k relevant chunks with metadata and relevance score."""
    collection = _get_collection()
    query_embedding = embed([prompt])[0]

    where = {"type": doc_type_filter} if doc_type_filter else None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    return [
        {
            "text": doc,
            "metadata": meta,
            "relevance_score": round(1 - dist, 4),
        }
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ]


def collection_count() -> int:
    return _get_collection().count()
