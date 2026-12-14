from app.database.chroma_db import store_document_chunks
from app.services.document_processor import process_document
from app.services.embedding_service import generate_document_embeddings


def process_and_store_document(
    file_path: str,
    document_id: str,
    workspace_id: str,
    filename: str
):
    """
    Extract, chunk, embed and store an uploaded document.
    """

    # Step 1: Extract text and divide it into chunks
    chunks = process_document(file_path)

    if not chunks:
        raise ValueError("No text chunks were generated.")

    # Step 2: Generate embeddings for the chunks
    embeddings = generate_document_embeddings(chunks)

    # Step 3: Store chunks and embeddings in ChromaDB
    stored_ids = store_document_chunks(
        chunks=chunks,
        embeddings=embeddings,
        document_id=document_id,
        workspace_id=workspace_id,
        filename=filename
    )

    # Step 4: Return document processing details
    return {
        "document_id": document_id,
        "total_chunks": len(stored_ids),
        "status": "processed"
    }