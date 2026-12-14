from app.services.answer_service import (
    FALLBACK_MESSAGE,
    generate_answer,
)
from app.services.retrieval_service import search_relevant_chunks


def process_question(question: str, workspace_id: str):
    """
    Retrieve relevant document chunks and generate
    an answer using only the retrieved document content.
    """

    # Step 1: Retrieve relevant chunks from ChromaDB.
    relevant_chunks = search_relevant_chunks(
        question,
        workspace_id
    )

    # Step 2: Return fallback if no relevant chunks exist.
    if not relevant_chunks:
        return {
            "answer": FALLBACK_MESSAGE,
            "sources": []
        }

    # Step 3: Generate an answer using retrieved document text.
    answer = generate_answer(
        question,
        relevant_chunks
    )

    # Step 4: Remove duplicate source entries.
    unique_sources = {}

    for chunk in relevant_chunks:
        key = (
            chunk["document_id"],
            chunk["page_number"]
        )

        unique_sources[key] = {
            "document_id": chunk["document_id"],
            "page_number": chunk["page_number"]
        }

    return {
        "answer": answer,
        "sources": list(unique_sources.values())
    }