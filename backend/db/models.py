# backend/db/models.py
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime
from backend.db.database import Base

class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    source_chunks = Column(Text, nullable=True)   # stored as JSON string
    answer_found = Column(Boolean, nullable=False)
    response_time_ms = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)