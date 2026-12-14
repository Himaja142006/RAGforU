from pathlib import Path
from uuid import uuid4

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import FRONTEND_ORIGINS
from app.database.chroma_db import (
    delete_document_chunks,
    delete_workspace_chunks,
    get_workspace_documents,
    revoke_workspace_session,
)
from app.services.document_service import process_and_store_document
from app.services.qa_service import process_question
from app.services.session_service import (
    create_session,
    verify_session,
)
from app.utils.file_storage import save_uploaded_file
from app.utils.file_validation import (
    validate_batch_size,
    validate_total_upload_size,
)
from app.utils.session_auth import get_current_workspace

# Create the FastAPI application.
app = FastAPI(
    title="RAGforU API",
    description="A document-grounded AI assistant.",
    version="1.0.0"
)


# Configure CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Root endpoint.
@app.get("/")
def home():
    return {
        "message": "Welcome to RAGforU API!",
        "status": "Backend is running successfully."
    }


# Health-check endpoint.
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Migrate an existing workspace.
@app.post("/session/migrate")
def migrate_existing_session(
    ragforu_session: str = Cookie(default=None)
):
    """
    Migrate the existing cookie-based workspace
    to the new token-based workspace system.

    The existing workspace ID is preserved, so
    previously uploaded documents remain accessible.
    """

    if not ragforu_session:
        raise HTTPException(
            status_code=401,
            detail="Existing session not found."
        )

    old_workspace_id = verify_session(ragforu_session)

    if not old_workspace_id:
        raise HTTPException(
            status_code=401,
            detail="Existing session is invalid or expired."
        )

    session = create_session(
        workspace_id=old_workspace_id
    )

    return {
        "message": "Existing workspace migrated successfully.",
        "status": "active",
        "workspace_id": session["workspace_id"],
        "workspace_token": session["session_token"]
    }


# Create a new conversation workspace.
@app.post("/session")
def create_anonymous_session():
    """
    Create a new workspace and return its signed token.

    The frontend must store this token with the
    corresponding conversation.
    """

    session = create_session()

    return {
        "message": "Workspace created successfully.",
        "status": "active",
        "workspace_id": session["workspace_id"],
        "workspace_token": session["session_token"]
    }


# Verify the active conversation workspace.
@app.get("/session")
def verify_anonymous_session(
    workspace_id: str = Depends(get_current_workspace)
):
    return {
        "message": "Workspace is valid.",
        "status": "active",
        "workspace_id": workspace_id
    }


# Upload and process documents.
@app.post("/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    workspace_id: str = Depends(get_current_workspace)
):
    saved_files = []
    processed_document_ids = []

    try:
        validate_batch_size(files)

        for upload_file in files:
            saved_file = await save_uploaded_file(upload_file)
            saved_files.append(saved_file)

        total_size = sum(
            Path(file["file_path"]).stat().st_size
            for file in saved_files
        )

        validate_total_upload_size(total_size)

        uploaded_documents = []

        for saved_file in saved_files:
            document_id = str(uuid4())

            result = process_and_store_document(
                file_path=saved_file["file_path"],
                document_id=document_id,
                workspace_id=workspace_id,
                filename=saved_file["original_filename"]
            )

            processed_document_ids.append(document_id)

            uploaded_documents.append({
                "document_id": document_id,
                "filename": saved_file["original_filename"],
                "total_chunks": result["total_chunks"],
                "status": result["status"]
            })

        return {
            "message": "Documents uploaded and processed successfully.",
            "documents": uploaded_documents
        }

    except Exception as e:
        for document_id in processed_document_ids:
            delete_document_chunks(
                document_id=document_id,
                workspace_id=workspace_id
            )

        if isinstance(e, HTTPException):
            raise e

        if isinstance(e, ValueError):
            raise HTTPException(
                status_code=400,
                detail=str(e)
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to process uploaded documents."
        )

    finally:
        for saved_file in saved_files:
            Path(saved_file["file_path"]).unlink(missing_ok=True)


# Retrieve documents belonging to the active workspace.
@app.get("/documents")
def list_documents(
    workspace_id: str = Depends(get_current_workspace)
):
    documents = get_workspace_documents(workspace_id)

    return {
        "documents": documents,
        "total_documents": len(documents)
    }


# Delete a document from the active workspace.
@app.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    workspace_id: str = Depends(get_current_workspace)
):
    documents = get_workspace_documents(workspace_id)

    document_exists = any(
        document["document_id"] == document_id
        for document in documents
    )

    if not document_exists:
        raise HTTPException(
            status_code=404,
            detail="Document not found in this workspace."
        )

    delete_document_chunks(
        document_id=document_id,
        workspace_id=workspace_id
    )

    return {
        "message": "Document deleted successfully.",
        "document_id": document_id
    }


# Chat request model.
class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000
    )


# Ask questions about uploaded documents.
@app.post("/chat")
def chat_with_documents(
    request: ChatRequest,
    workspace_id: str = Depends(get_current_workspace)
):
    try:
        result = process_question(
            question=request.question.strip(),
            workspace_id=workspace_id
        )

        return result

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to process your question. Please try again."
        )


# Delete the active workspace.
@app.delete("/workspace")
def delete_workspace(
    workspace_id: str = Depends(get_current_workspace)
):
    try:
        delete_workspace_chunks(workspace_id)
        revoke_workspace_session(workspace_id)

        return {
            "message": "Workspace deleted successfully."
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to delete the workspace."
        )