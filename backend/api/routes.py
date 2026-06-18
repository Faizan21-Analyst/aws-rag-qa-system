import time
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import QueryLog
from backend.db.analytics import get_analytics
from backend.rag.ingestor import ingest_pdf
from backend.rag.generator import generate_answer
from backend.api.schemas import AskRequest, AskResponse, AnalyticsResponse, IngestResponse

router = APIRouter()


@router.post("/ingest", response_model=IngestResponse)
def ingest(db: Session = Depends(get_db)):
    """Parse, chunk, embed and store the AWS agreement PDF."""
    try:
        chunks_stored = ingest_pdf()
        return IngestResponse(
            message="PDF ingested successfully.",
            chunks_stored=chunks_stored
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)):
    """Run RAG pipeline and log the interaction to SQL."""
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    start = time.time()
    result = generate_answer(request.query)
    response_time_ms = round((time.time() - start) * 1000, 2)

    # Log to SQL
    log = QueryLog(
        query=request.query,
        answer=result["answer"],
        source_chunks=json.dumps(result["sources"]),
        answer_found=result["answer_found"],
        response_time_ms=response_time_ms,
    )
    db.add(log)
    db.commit()

    return AskResponse(
        query=request.query,
        answer=result["answer"],
        sources=result["sources"],
        answer_found=result["answer_found"],
        response_time_ms=response_time_ms,
    )


@router.get("/analytics", response_model=AnalyticsResponse)
def analytics(db: Session = Depends(get_db)):
    """Return SQL-backed usage analytics."""
    return get_analytics(db)