import fitz  # pymupdf
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from pathlib import Path

# Constants - justified in README:
# 700 chars fits one AWS agreement section/clause without losing context
# 150 char overlap prevents cutting mid-sentence at boundaries
CHUNK_SIZE = 700
CHUNK_OVERLAP = 150
PDF_PATH = Path("backend/data/AWS Customer Agreement.pdf")
CHROMA_PATH = "backend/chroma_store"
COLLECTION_NAME = "aws_agreement"

# Load embedding model once at module level (avoid reloading)
embedder = SentenceTransformer("all-MiniLM-L6-v2")


def parse_pdf(path: Path) -> str:
    """Extract all text from PDF using pymupdf."""
    doc = fitz.open(path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    doc.close()
    return full_text


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Paragraph-aware chunking with overlap.
    Splits text into paragraphs first, then greedily packs paragraphs into
    chunks up to chunk_size, falling back to character-level splitting only
    if a single paragraph itself exceeds chunk_size. This avoids cutting
    clauses (e.g. numbered sections like '2.5 End Users...') mid-sentence,
    which was hurting retrieval relevance for those sections.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    # Further split on single newlines too, since pymupdf sometimes
    # uses single \n between visually distinct lines/paragraphs
    refined = []
    for p in paragraphs:
        refined.extend([line.strip() for line in p.split("\n") if line.strip()])

    chunks = []
    current = ""

    for para in refined:
        if len(current) + len(para) + 1 <= chunk_size:
            current = f"{current} {para}".strip()
        else:
            if current:
                chunks.append(current)
            # If a single paragraph is itself too long, hard-split it
            if len(para) > chunk_size:
                start = 0
                while start < len(para):
                    end = start + chunk_size
                    chunks.append(para[start:end].strip())
                    start += chunk_size - overlap
                current = ""
            else:
                current = para

    if current:
        chunks.append(current)

    # Add overlap between consecutive chunks for context continuity
    overlapped_chunks = []
    for i, chunk in enumerate(chunks):
        if i == 0:
            overlapped_chunks.append(chunk)
        else:
            prev_tail = chunks[i - 1][-overlap:]
            overlapped_chunks.append(f"{prev_tail} {chunk}")

    return overlapped_chunks


def get_chroma_collection():
    """Return the ChromaDB collection (used by retriever too)."""
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    return collection


def ingest_pdf() -> int:
    """
    Full ingestion pipeline:
    1. Parse PDF
    2. Chunk text
    3. Generate embeddings
    4. Store in ChromaDB
    Returns number of chunks stored.
    """
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"PDF not found at {PDF_PATH}")

    print("Parsing PDF...")
    text = parse_pdf(PDF_PATH)

    print("Chunking text...")
    chunks = chunk_text(text)
    print(f"Total chunks: {len(chunks)}")

    print("Generating embeddings...")
    embeddings = embedder.encode(chunks, show_progress_bar=True).tolist()

    print("Storing in ChromaDB...")
    collection = get_chroma_collection()

    # Clear existing data before re-ingesting
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    collection.add(
        ids=[f"chunk_{i}" for i in range(len(chunks))],
        documents=chunks,
        embeddings=embeddings,
    )

    print(f"Ingestion complete. {len(chunks)} chunks stored.")
    return len(chunks)


if __name__ == "__main__":
    ingest_pdf()