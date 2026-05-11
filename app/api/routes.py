import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.config import get_settings
from app.generation.claude_client import build_context, generate_response
from app.ingestion.db_loader import extract_table_from_prompt, fetch_table_data
from app.retrieval.vector_store import collection_count, query as vector_query

logger = logging.getLogger(__name__)
router = APIRouter()


class QueryRequest(BaseModel):
    prompt: str
    user_id: Optional[str] = None


class QueryResponse(BaseModel):
    answer: str
    sources: List[str]
    db_table_used: Optional[str] = None


@router.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    s = get_settings()

    # Retrieve relevant file/doc/code chunks
    chunks = vector_query(request.prompt, top_k=s.top_k_results)

    # Determine database context
    db_context = ""
    db_table_used = None

    specific_table = extract_table_from_prompt(request.prompt)

    if specific_table:
        db_context = fetch_table_data(specific_table)
        db_table_used = specific_table
        logger.info(f"User specified table '{specific_table}' — fetching directly")
    else:
        # Use semantic search on indexed schemas to find the most relevant table
        schema_chunks = vector_query(request.prompt, top_k=2, doc_type_filter="db_schema")
        if schema_chunks:
            closest_table = schema_chunks[0]["metadata"].get("table_name")
            if closest_table:
                db_context = fetch_table_data(closest_table)
                db_table_used = closest_table
                logger.info(f"No table specified — using closest match '{closest_table}'")

    context = build_context(chunks, db_context)
    answer = generate_response(request.prompt, context)

    sources = list({c["metadata"].get("source", "unknown") for c in chunks})
    if db_table_used:
        sources.append(f"db:{db_table_used}")

    return QueryResponse(answer=answer, sources=sources, db_table_used=db_table_used)


@router.get("/health")
async def health_check():
    return {"status": "ok", "indexed_chunks": collection_count()}
