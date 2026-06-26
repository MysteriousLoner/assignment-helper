import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings


async def save_upload(file: UploadFile, user_id: uuid.UUID) -> str:
    """Save an uploaded file to disk and return the file path."""
    upload_dir = Path(settings.upload_dir) / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename or "file").suffix if file.filename else ""
    unique_name = f"{uuid.uuid4()}{ext}"
    file_path = upload_dir / unique_name

    content = await file.read()
    file_path.write_bytes(content)
    await file.seek(0)

    return str(file_path)


async def parse_file(file: UploadFile) -> str:
    """Parse an uploaded file (PDF or DOCX) and return plain text."""
    content = await file.read()
    await file.seek(0)

    filename = (file.filename or "").lower()

    if filename.endswith(".pdf"):
        return _parse_pdf(content)
    elif filename.endswith(".docx"):
        return _parse_docx(content)
    else:
        return content.decode("utf-8", errors="replace")


def _parse_pdf(content: bytes) -> str:
    """Extract text from a PDF file."""
    from io import BytesIO
    from PyPDF2 import PdfReader
    reader = PdfReader(BytesIO(content))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _parse_docx(content: bytes) -> str:
    """Extract text from a DOCX file."""
    from io import BytesIO
    from docx import Document
    doc = Document(BytesIO(content))
    return "\n".join(p.text for p in doc.paragraphs)
