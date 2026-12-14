from app.database.chroma_db import collection
from app.services.embedding_service import generate_query_embedding

# Maximum number of chunks to retrieve
TOP_K = 5

# Initial maximum cosine distance for relevant results
MAX_COSINE_DISTANCE = 0.7


def retrieve_relevant_chunks(
    question: str,
    workspace_id: str
):
    """
    Retrieve the most relevant document chunks
    from the user's workspace.
    """

    # Check whether ChromaDB contains any documents
    if collection.count() == 0:
        return []

    # Convert the question into an embedding
    query_embedding = generate_query_embedding(question)

    # Search ChromaDB
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K,
        where={
            "workspace_id": workspace_id
        },
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_chunks = []

    # Extract the search results
    if results["documents"] and results["documents"][0]:

        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):
            retrieved_chunks.append({
                "text": document,
                "document_id": metadata["document_id"],
                "page_number": metadata.get("page_number"),
                "distance": distance
            })

    return retrieved_chunks

def filter_relevant_chunks(chunks: list):
    """
    Keep only chunks that pass the initial
    cosine-distance relevance threshold.
    """

    relevant_chunks = []

    for chunk in chunks:
        if chunk["distance"] <= MAX_COSINE_DISTANCE:
            relevant_chunks.append(chunk)

    return relevant_chunks

def search_relevant_chunks(
    question: str,
    workspace_id: str
):
    """
    Retrieve document chunks and filter
    out irrelevant results.
    """

    # Step 1: Retrieve chunks from ChromaDB
    chunks = retrieve_relevant_chunks(
        question,
        workspace_id
    )

    # Step 2: Filter irrelevant chunks
    relevant_chunks = filter_relevant_chunks(chunks)

    return relevant_chunks