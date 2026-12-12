# validates an uploaded resume file;extracts its text (PDF or TXT);
# returns a clear error when something is wrong.

from io import BytesIO
from pathlib import Path

from fastapi import HTTPException
from pypdf import PdfReader

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

# Check the file type
def extract_resume_text(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".txt"}:
        raise HTTPException(
            status_code=415,
            detail="Only PDF and TXT files are supported.",
        )
    # Check the file is not empty
    if not content:
        raise HTTPException(status_code=400, detail="File is empty.")
    # Check the size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 5 MB.",
        )
    # check if it is a PDF file
    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file.",
            )
        # Read the PDF
        try:
            reader = PdfReader(BytesIO(content))

            # Opens the PDF from memory.
            if reader.is_encrypted:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported.",
                )

            # Password-protected PDFs cannot be read, so they give a clear error.
            if len(reader.pages) > 30:
                raise HTTPException(
                    status_code=400,
                    detail="Maximum 30 PDF pages are supported.",
                )

            text = "\n".join(
                page.extract_text() or "" for page in reader.pages
            )

        # Error handling
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Could not read the PDF file.",
            )
    # Decode the text; TXT files
    else:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="TXT file must use UTF-8 encoding.",
            )
        # Reject binary content
        if any(ord(char) < 32 and char not in "\n\r\t" for char in text):
            raise HTTPException(
                status_code=400,
                detail="TXT file contains invalid binary content.",
            )
    # Check that there is readable text
    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="No readable text found. Use a text-based resume.",
        )

    return text.strip()
