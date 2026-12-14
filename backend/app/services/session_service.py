import base64
import hashlib
import hmac
import json
import secrets
import time

from app.config import SESSION_SECRET
from app.database.chroma_db import is_workspace_session_revoked

# Session validity: 30 days
SESSION_LIFETIME_SECONDS = 30 * 24 * 60 * 60


def create_session(workspace_id: str = None):
    """
    Create an anonymous workspace session.

    If a workspace ID is provided, create a new session
    token for that existing workspace.

    Otherwise, generate a new workspace ID.
    """

    if workspace_id is None:
        workspace_id = secrets.token_urlsafe(32)

    if not isinstance(workspace_id, str) or not workspace_id:
        raise ValueError("Invalid workspace ID.")

    if is_workspace_session_revoked(workspace_id):
        raise ValueError("This workspace session has been revoked.")

    payload = {
        "workspace_id": workspace_id,
        "expires_at": int(time.time()) + SESSION_LIFETIME_SECONDS
    }

    # Convert session information into JSON.
    payload_bytes = json.dumps(payload).encode("utf-8")

    # Encode the payload.
    encoded_payload = base64.urlsafe_b64encode(
        payload_bytes
    ).decode("utf-8").rstrip("=")

    # Generate a signature.
    signature = hmac.new(
        SESSION_SECRET.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256
    ).digest()

    encoded_signature = base64.urlsafe_b64encode(
        signature
    ).decode("utf-8").rstrip("=")

    # Combine payload and signature.
    session_token = f"{encoded_payload}.{encoded_signature}"

    return {
        "workspace_id": workspace_id,
        "session_token": session_token
    }


def verify_session(session_token: str):
    """
    Verify the session signature and expiration.
    """

    try:
        encoded_payload, encoded_signature = session_token.split(".")

        # Recalculate the signature.
        expected_signature = hmac.new(
            SESSION_SECRET.encode("utf-8"),
            encoded_payload.encode("utf-8"),
            hashlib.sha256
        ).digest()

        expected_encoded_signature = base64.urlsafe_b64encode(
            expected_signature
        ).decode("utf-8").rstrip("=")

        # Compare signatures securely.
        if not hmac.compare_digest(
            encoded_signature,
            expected_encoded_signature
        ):
            return None

        # Decode the session payload.
        padding = "=" * (-len(encoded_payload) % 4)

        payload_bytes = base64.urlsafe_b64decode(
            encoded_payload + padding
        )

        payload = json.loads(payload_bytes.decode("utf-8"))

        # Check session expiration.
        if int(time.time()) >= payload["expires_at"]:
            return None

        workspace_id = payload["workspace_id"]

        if not isinstance(workspace_id, str) or not workspace_id:
            return None

        if is_workspace_session_revoked(workspace_id):
            return None

        return workspace_id

    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None