# backend/main.py
from fastapi import FastAPI
from backend.db.database import engine, Base
from backend.api.routes import router

# Create SQL tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AWS Agreement RAG Q&A API",
    description="RAG-based Q&A system over the AWS Customer Agreement, with SQL usage analytics.",
    version="1.0.0",
)

app.include_router(router)


@app.get("/")
def root():
    return {"message": "AWS RAG API is running. Visit /docs for API documentation."}