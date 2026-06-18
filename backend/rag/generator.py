import os
from groq import Groq
from dotenv import load_dotenv
from backend.rag.retriever import retrieve

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"

NOT_FOUND_PHRASE = "not found in the document"


def generate_answer(query: str) -> dict:
    """
    Full RAG pipeline:
    1. Retrieve relevant chunks
    2. Build prompt with context
    3. Call Groq LLM
    4. Return answer + sources + answer_found flag
    """
    chunks = retrieve(query)

    if not chunks:
        return {
            "answer": "I could not find relevant information in the document.",
            "sources": [],
            "answer_found": False,
        }

    # Build context from top chunks
    context = "\n\n---\n\n".join([c["text"] for c in chunks])

    prompt = f"""You are an assistant that answers questions strictly based on the provided document context.

Context from AWS Customer Agreement:
{context}

Question: {query}

Instructions:
- Answer using ONLY the context above.
- If the answer is not in the context, respond exactly with: "{NOT_FOUND_PHRASE}"
- Be concise and precise.

Answer:"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,  # deterministic answers
    )

    answer = response.choices[0].message.content.strip()
    answer_found = NOT_FOUND_PHRASE not in answer.lower()

    return {
        "answer": answer,
        "sources": [c["text"] for c in chunks],
        "answer_found": answer_found,
    }