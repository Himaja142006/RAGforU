import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import TEMP_UPLOAD_DIR
from app.utils.file_validation import (
    MAX_FILE_SIZE,
    validate_file_content,
    validate_file_extension,
    validate_file_size,
)


async def save_uploaded_file(upload_file: UploadFile):
    """
    Temporarily save an uploaded document
    using a randomly generated filename.
    """

    original_filename = upload_file.filename or ""

    # Validate file extension
    validate_file_extension(original_filename)

    # Generate a unique filename
    extension = Path(original_filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{extension}"

    file_path = TEMP_UPLOAD_DIR / unique_filename

    total_size = 0

    try:
        # Save the uploaded file in small portions
        with open(file_path, "wb") as destination:

            while True:
                content = await upload_file.read(1024 * 1024)

                if not content:
                    break

                total_size += len(content)

                # Enforce individual file-size limit
                if total_size > MAX_FILE_SIZE:
                    raise ValueError(
                        "File size exceeds the 10 MB limit."
                    )

                destination.write(content)

        # Validate final file size
        validate_file_size(total_size)

        # Validate actual file content
        validate_file_content(str(file_path))

        return {
            "file_path": str(file_path),
            "original_filename": original_filename
        }

    except Exception:
        # Remove incomplete or invalid uploads
        file_path.unlink(missing_ok=True)
        raise

    finally:
        await upload_file.close()