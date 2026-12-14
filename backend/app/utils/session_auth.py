from fastapi import Header, HTTPException, status

from app.services.session_service import verify_session


def get_current_workspace(
    x_workspace_token: str = Header(default=None)
):
    """
    Authenticate the active conversation using its
    signed workspace token and return its workspace ID.
    """

    # Check whether the workspace token exists.
    if not x_workspace_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Workspace token not found. Please start a new chat."
        )

    # Verify the workspace token.
    workspace_id = verify_session(x_workspace_token)

    # Reject invalid, expired, or revoked tokens.
    if not workspace_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired workspace. Please start a new chat."
        )

    return workspace_id