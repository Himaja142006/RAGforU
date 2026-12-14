from pathlib import Path

import fitz

from app.services.chunking_service import chunk_extracted_pages


def extract_text_from_pdf(file_path: str):
    """
    Extract text from every page of a PDF document.
    """

    extracted_pages = []

    try:
        with fitz.open(file_path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                page_text = page.get_text("text").strip()

                if page_text:
                    extracted_pages.append({
                        "page_number": page_number,
                        "text": page_text
                    })

    except Exception as e:
        raise ValueError(f"Unable to read PDF document: {str(e)}")

    if not extracted_pages:
        raise ValueError(
            "No extractable text found in the PDF. "
            "The document may be scanned or empty."
        )

    return extracted_pages

from docx import Document


def extract_text_from_docx(file_path: str):
    """
    Extract text from a DOCX document.
    """

    try:
        document = Document(file_path)

        extracted_pages = []

        full_text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        )

        if full_text.strip():
            extracted_pages.append({
                "page_number": None,
                "text": full_text
            })

    except Exception as e:
        raise ValueError(f"Unable to read DOCX document: {str(e)}")

    if not extracted_pages:
        raise ValueError("No extractable text found in the DOCX document.")

    return extracted_pages

def extract_text_from_txt(file_path: str):
    """
    Extract text from a TXT document.
    """

    try:
        try:
            with open(file_path, "r", encoding="utf-8-sig") as file:
                text = file.read()

        except UnicodeDecodeError:
            with open(file_path, "r", encoding="cp1252") as file:
                text = file.read()

    except Exception as e:
        raise ValueError(f"Unable to read TXT document: {str(e)}")

    if not text.strip():
        raise ValueError("The TXT document is empty.")

    return [{
        "page_number": None,
        "text": text
    }]

def extract_text(file_path: str):
    """
    Automatically identify the document format
    and call the appropriate extraction function.
    """

    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        return extract_text_from_pdf(file_path)

    elif extension == ".docx":
        return extract_text_from_docx(file_path)

    elif extension == ".txt":
        return extract_text_from_txt(file_path)

    else:
        raise ValueError(
            "Unsupported document format. "
            "Please upload PDF, DOCX or TXT files."
        )

def process_document(file_path: str):
    """
    Extract text from a document and divide it into chunks.
    """

    # Step 1: Extract document text
    extracted_pages = extract_text(file_path)

    # Step 2: Divide extracted text into chunks
    chunks = chunk_extracted_pages(extracted_pages)

    # Step 3: Return extracted chunks
    return chunks    