from sentence_transformers import SentenceTransformer, CrossEncoder
from backend.rag.ingestor import get_chroma_collection, embedder

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

TOP_K = 10          # retrieve top 10 from ChromaDB
RERANK_TOP_K = 3   # after reranking, keep top 3 for LLM context


def retrieve(query: str) -> list[dict]:
    """
    Two-stage retrieval:
    1. Embedding similarity search in ChromaDB (top 5)
    2. CrossEncoder reranking (keep top 3)
    Returns list of dicts with 'text' and 'score'.
    """
    collection = get_chroma_collection()

    # Stage 1: embedding search
    query_embedding = embedder.encode(query).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K,
    )

    chunks = results["documents"][0]  # list of chunk texts

    if not chunks:
        return []

    # Stage 2: rerank with CrossEncoder
    pairs = [[query, chunk] for chunk in chunks]
    scores = reranker.predict(pairs)

    # Zip chunks with scores, sort descending
    ranked = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)

    return [
        {"text": chunk, "score": float(score)}
        for chunk, score in ranked[:RERANK_TOP_K]
    ]