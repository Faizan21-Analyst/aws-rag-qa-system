from pydantic import BaseModel
from datetime import datetime


class AskRequest(BaseModel):
    query: str


class AskResponse(BaseModel):
    query: str
    answer: str
    sources: list[str]
    answer_found: bool
    response_time_ms: float


class AnalyticsResponse(BaseModel):
    total_queries: int
    avg_response_time_ms: float
    most_frequent_queries: list[dict]
    unanswered_queries: list[dict]


class IngestResponse(BaseModel):
    message: str
    chunks_stored: int