# backend/db/analytics.py
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_analytics(db: Session) -> dict:
    """
    Run SQL analytics queries on query_logs table.
    Returns most frequent queries, unanswered queries, avg latency.
    """

    # Most frequently asked questions
    frequent_queries = db.execute(text("""
        SELECT query, COUNT(*) as count
        FROM query_logs
        GROUP BY query
        ORDER BY count DESC
        LIMIT 10
    """)).fetchall()

    # Queries where answer was not found
    unanswered = db.execute(text("""
        SELECT query, created_at
        FROM query_logs
        WHERE answer_found = 0
        ORDER BY created_at DESC
        LIMIT 10
    """)).fetchall()

    # Average response latency
    avg_latency = db.execute(text("""
        SELECT ROUND(AVG(response_time_ms), 2) as avg_ms
        FROM query_logs
    """)).fetchone()

    # Total queries count
    total = db.execute(text("""
        SELECT COUNT(*) as total FROM query_logs
    """)).fetchone()

    return {
        "total_queries": total[0],
        "avg_response_time_ms": avg_latency[0] or 0.0,
        "most_frequent_queries": [
            {"query": row[0], "count": row[1]} for row in frequent_queries
        ],
        "unanswered_queries": [
            {"query": row[0], "created_at": str(row[1])} for row in unanswered
        ],
    }