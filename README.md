# AWS Customer Agreement — RAG Q&A System

A Retrieval-Augmented Generation (RAG) system that answers questions about the AWS Customer Agreement, with a FastAPI backend, SQL-based usage logging, and a Streamlit analytics dashboard.

## Architecture Overview

```
┌─────────────┐      HTTP       ┌──────────────┐
│  Streamlit  │ ───────────────▶│   FastAPI    │
│  Frontend   │ ◀─────────────── │   Backend    │
└─────────────┘                 └──────┬───────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
            ┌───────────────┐   ┌──────────────┐   ┌────────────────┐
            │  RAG Pipeline │   │  SQLite DB   │   │  Groq LLM API  │
            │  (Ingestor +  │   │ (query_logs) │   │ (llama-3.3-70b)│
            │  Retriever +  │   └──────────────┘   └────────────────┘
            │  Generator)   │
            └───────┬───────┘
                     ▼
            ┌───────────────┐
            │   ChromaDB    │
            │ (vector store)│
            └───────────────┘
```

**Flow for an `/ask` request:**
1. User query embedded using `all-MiniLM-L6-v2` (sentence-transformers)
2. ChromaDB similarity search returns top-10 candidate chunks
3. A CrossEncoder (`ms-marco-MiniLM-L-6-v2`) reranks those 10 down to the top 3 most relevant
4. The top 3 chunks are inserted into a strict prompt and sent to Groq's `llama-3.3-70b-versatile`
5. The model is instructed to answer only from context, or say so if the answer isn't present
6. The query, answer, sources, and latency are logged to SQLite
7. The response (answer + sources + latency) is returned to the user

## Project Structure

```
aws-rag-assignment/
├── backend/
│   ├── main.py                 # FastAPI entry point
│   ├── rag/
│   │   ├── ingestor.py         # PDF parsing, chunking, embedding, ChromaDB storage
│   │   ├── retriever.py        # Embedding search + CrossEncoder reranking
│   │   └── generator.py        # Prompt construction + Groq LLM call
│   ├── db/
│   │   ├── models.py           # SQLAlchemy QueryLog model
│   │   ├── database.py         # SQLite engine/session setup
│   │   └── analytics.py        # SQL analytics queries
│   ├── api/
│   │   ├── routes.py           # /ingest, /ask, /analytics endpoints
│   │   └── schemas.py          # Pydantic request/response models
│   └── data/
│       └── aws_agreement.pdf   # Source document
├── frontend/
│   └── app.py                  # Streamlit chat + analytics dashboard
├── tests/
│   └── test_queries.py         # Seeds 30 test queries for analytics data
├── requirements.txt
└── README.md
```

## Setup & Run Instructions

### Prerequisites
- Python 3.10+
- A free Groq API key from [console.groq.com](https://console.groq.com)

### 1. Clone and set up the environment

```bash
git clone <your-repo-url>
cd aws-rag-assignment

python -m venv env
source env/bin/activate        # macOS/Linux
env\Scripts\activate           # Windows

pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Add the source document

Place the AWS Customer Agreement PDF at:
```
backend/data/AWS Customer Agreement.pdf
```

### 4. Start the backend (Terminal 1)

```bash
uvicorn backend.main:app --reload
```

Visit `http://127.0.0.1:8000/docs` to confirm the API is running.

### 5. Ingest the document

From the Swagger UI, call `POST /ingest` once (or run `python -m backend.rag.ingestor` directly). This parses, chunks, embeds, and stores the PDF in ChromaDB.

### 6. Start the frontend (Terminal 2 — separate process)

```bash
streamlit run frontend/app.py
```

Visit `http://localhost:8501` to use the chat interface and analytics dashboard.

### 7. (Optional) Seed analytics with test queries

With the backend running, in a third terminal:

```bash
python tests/test_queries.py
```

This fires 30 queries (25 answerable, 5 out-of-scope) against `/ask` to populate the logs table with realistic data.

## Key Design Decisions

### Chunking strategy
The chunker is **paragraph-aware**, not a fixed character-count slice. The AWS agreement is structured around numbered clauses (e.g. "2.5 End Users..."), and naive fixed-character chunking was found to split single clauses across two chunks, weakening their embedding similarity to relevant queries. The chunker instead packs whole paragraphs/lines into chunks up to **700 characters**, with a **150-character overlap** between consecutive chunks so that sentences near a chunk boundary still appear in full in at least one chunk. Paragraphs longer than the chunk size are hard-split as a fallback.

### Retrieval: two-stage (embedding search + reranking)
A single embedding similarity search is fast but imprecise for legal text, where many clauses use similar boilerplate language. The pipeline retrieves the **top 10** candidates by cosine similarity (ChromaDB, `all-MiniLM-L6-v2`), then reranks them with a **CrossEncoder** (`ms-marco-MiniLM-L-6-v2`), which scores each (query, chunk) pair jointly rather than independently. The **top 3** reranked chunks are passed to the LLM. This two-stage approach noticeably improved retrieval precision over embedding search alone during testing.

### LLM choice
`llama-3.3-70b-versatile` via the Groq API was chosen for its low latency and zero cost (free tier), which matters both for usability and for keeping the "average response latency" analytics metric meaningful. The model is called at `temperature=0.0` for deterministic, repeatable answers, with an explicit instruction to answer only from the provided context and state when the answer isn't present — to avoid hallucination.

### SQL logging schema
Each `/ask` call is logged to a `query_logs` table with: the query text, the generated answer, the source chunks (as JSON), an `answer_found` boolean flag, response latency in milliseconds, and a timestamp. This schema directly supports the three required analytics views (frequent queries, unanswered queries, average latency) via simple `GROUP BY`/`COUNT`/`AVG` SQL queries.

## Known Limitations

- **Table-structured content retrieves poorly.** Sections like the Governing Law/Courts table (Section 12 definitions) are split across pages with sparse surrounding text, so their embeddings don't strongly match natural-language questions like "what is the governing law?" This is a known weakness of dense embedding retrieval on structured/tabular content; a production system would likely extract such tables separately and index them with synthetic Q&A pairs or keyword-based retrieval as a fallback.
- **Out-of-document references are correctly flagged as "not found."** Terms like the "Acceptable Use Policy" or "AWS Trademark Guidelines" are defined in the agreement only as named pointers to external URLs — their actual contents aren't in this document. The system correctly reports these as not found rather than fabricating policy details, which is the intended anti-hallucination behavior per the assignment spec.

## Tech Stack

| Component | Choice |
|---|---|
| PDF Parsing | PyMuPDF (fitz) |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`) |
| Vector Store | ChromaDB (persistent, local) |
| Reranking | CrossEncoder (`ms-marco-MiniLM-L-6-v2`) |
| LLM | Groq (`llama-3.3-70b-versatile`) |
| Backend | FastAPI + Pydantic |
| Database | SQLite + SQLAlchemy |
| Frontend | Streamlit |
