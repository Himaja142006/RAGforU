from pathlib import Path

import fitz
from app.services.document_processor import extract_text
from docx import Document

# Create a temporary folder for test documents
TEST_DIR = Path("test_documents")
TEST_DIR.mkdir(exist_ok=True)


# Sample text
sample_text = "RAGforU is a document-grounded AI assistant."


# Create a TXT file
txt_path = TEST_DIR / "sample.txt"
txt_path.write_text(sample_text, encoding="utf-8")


# Create a DOCX file
docx_path = TEST_DIR / "sample.docx"
doc = Document()
doc.add_paragraph(sample_text)
doc.save(docx_path)


# Create a PDF file
pdf_path = TEST_DIR / "sample.pdf"

pdf = fitz.open()
page = pdf.new_page()
page.insert_text((50, 50), sample_text)
pdf.save(pdf_path)
pdf.close()


# Test all three document formats
for file_path in [txt_path, docx_path, pdf_path]:

    print(f"\nTesting: {file_path.name}")

    extracted_content = extract_text(str(file_path))

    for item in extracted_content:
        print("Extracted text:", item["text"])

    print("Extraction successful!")


print("\nAll document extraction tests completed.")