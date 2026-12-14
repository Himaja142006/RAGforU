from google import genai
from google.genai import types

from app.config import EMBEDDING_MODEL, GEMINI_API_KEY

# Create Gemini API client
client = genai.Client(api_key=GEMINI_API_KEY)


def generate_embeddings(texts: list, task_type: str):
    """
    Convert a list of text strings into numerical embeddings.
    """

    if not texts:
        raise ValueError("No text provided for embedding.")

    try:
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type=task_type
            )
        )

        return [
            embedding.values
            for embedding in response.embeddings
        ]

    except Exception as e:
        raise RuntimeError(
            f"Unable to generate embeddings: {str(e)}"
        )


def generate_document_embeddings(chunks: list):
    """
    Generate embeddings for document chunks.
    """

    texts = [chunk["text"] for chunk in chunks]

    return generate_embeddings(
        texts,
        task_type="RETRIEVAL_DOCUMENT"
    )


def generate_query_embedding(question: str):
    """
    Generate an embedding for the user's question.
    """

    embeddings = generate_embeddings(
        [question],
        task_type="RETRIEVAL_QUERY"
    )

    return embeddings[0]