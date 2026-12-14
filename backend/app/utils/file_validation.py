import zipfile
from pathlib import Path

# Supported document formats
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# Maximum size allowed for a single file (10 MB)
MAX_FILE_SIZE = 10 * 1024 * 1024

# Maximum number of files allowed in one upload batch
MAX_FILES_PER_BATCH = 5

# Maximum combined size allowed (50 MB)
MAX_TOTAL_UPLOAD_SIZE = 50 * 1024 * 1024


def validate_file_extension(filename: str):
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}. "
            "Please upload PDF, DOCX or TXT files."
        )


def validate_file_size(file_size: int):
    if file_size <= 0:
        raise ValueError("The uploaded file is empty.")

    if file_size > MAX_FILE_SIZE:
        raise ValueError("File size exceeds the 10 MB limit.")


def validate_batch_size(files):
    if len(files) == 0:
        raise ValueError("Please upload at least one document.")

    if len(files) > MAX_FILES_PER_BATCH:
        raise ValueError("You can upload a maximum of 5 files at a time.")

def validate_total_upload_size(total_size: int):
    """
    Validate the combined size of uploaded files.
    """

    if total_size > MAX_TOTAL_UPLOAD_SIZE:
        raise ValueError(
            "The combined size of uploaded files "
            "exceeds the 50 MB limit."
        )    

def validate_file_content(file_path: str):
    """
    Check whether the actual file content matches
    its declared file extension.
    """

    extension = Path(file_path).suffix.lower()

    try:
        if extension == ".pdf":
            with open(file_path, "rb") as file:
                if not file.read(5).startswith(b"%PDF-"):
                    raise ValueError("Invalid PDF file content.")

        elif extension == ".docx":
            if not zipfile.is_zipfile(file_path):
                raise ValueError("Invalid DOCX file content.")

            with zipfile.ZipFile(file_path, "r") as document:
                if "word/document.xml" not in document.namelist():
                    raise ValueError("Invalid DOCX document structure.")

        elif extension == ".txt":
            try:
                with open(file_path, "r", encoding="utf-8-sig") as file:
                    file.read()
            except UnicodeDecodeError:
                with open(file_path, "r", encoding="cp1252") as file:
                    file.read()

    except (OSError, zipfile.BadZipFile) as e:
        raise ValueError(f"Unable to validate uploaded file: {str(e)}")    