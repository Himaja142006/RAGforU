import chromadb

from app.config import CHROMA_DB_DIR

# Create a persistent ChromaDB client
client = chromadb.PersistentClient(
    path=str(CHROMA_DB_DIR)
)


# Create or connect to the RAGforU collection
collection = client.get_or_create_collection(
    name="ragforu_documents",
    metadata={
        "hnsw:space": "cosine"
    }
)

import uuid


def store_document_chunks(
    chunks: list,
    embeddings: list,
    document_id: str,
    workspace_id: str,
    filename: str
):
    """
    Store document chunks and their embeddings in ChromaDB.
    """

    if len(chunks) != len(embeddings):
        raise ValueError(
            "The number of chunks and embeddings must match."
        )

    if not chunks:
        raise ValueError("No document chunks to store.")

    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:
        ids.append(str(uuid.uuid4()))

        documents.append(chunk["text"])

        metadata = {
            "document_id": document_id,
            "workspace_id": workspace_id,
            "filename": filename
        }

        # Store page number when available
        if chunk["page_number"] is not None:
            metadata["page_number"] = chunk["page_number"]

        metadatas.append(metadata)

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas
    )

    return ids

def delete_document_chunks(
    document_id: str,
    workspace_id: str
):
    """
    Delete all chunks belonging to a specific
    document within a particular workspace.
    """

    collection.delete(
        where={
            "$and": [
                {"document_id": document_id},
                {"workspace_id": workspace_id}
            ]
        }
    )

    return {
        "message": "Document chunks deleted successfully."
    }

def get_workspace_documents(workspace_id: str):
    """
    Retrieve all documents belonging to a workspace.
    """

    # Get all chunks belonging to this workspace
    results = collection.get(
        where={
            "workspace_id": workspace_id
        },
        include=["metadatas"]
    )

    documents = {}

    # Safely handle an empty workspace
    metadatas = results.get("metadatas") or []

    # Group chunks belonging to the same document
    for metadata in metadatas:

        document_id = metadata["document_id"]

        if document_id not in documents:
            documents[document_id] = {
                "document_id": document_id,
                "filename": metadata["filename"],
                "total_chunks": 0,
                "status": "processed"
            }

        documents[document_id]["total_chunks"] += 1

    # Return the documents as a list
    return list(documents.values())

def delete_workspace_chunks(workspace_id: str):
    """
    Delete all document chunks belonging to a workspace.
    """

    collection.delete(
        where={
            "workspace_id": workspace_id
        }
    )

    return {
        "message": "All workspace documents deleted successfully."
    }

revoked_sessions = client.get_or_create_collection(
    name="ragforu_revoked_sessions"
)


def revoke_workspace_session(workspace_id: str):
    revoked_sessions.upsert(
        ids=[workspace_id],
        documents=["Revoked workspace session"],
        metadatas=[{"workspace_id": workspace_id}]
    )


def is_workspace_session_revoked(workspace_id: str):
    result = revoked_sessions.get(
        ids=[workspace_id]
    )

    return len(result["ids"]) > 0