import base64
import io
import os
import re
from pathlib import Path

import httpx
from docx import Document
from pypdf import PdfReader


def normalize_text(text: str) -> str:
    """Collapse excessive whitespace while preserving readable line breaks."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def extract_text_from_pdf(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    pages = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(page_text)
    return normalize_text("\n".join(pages))


def extract_text_from_docx(content: bytes) -> str:
    doc = Document(io.BytesIO(content))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                parts.append(row_text)

    return normalize_text("\n".join(parts))


def extract_text_from_txt(content: bytes) -> str:
    try:
        raw = content.decode("utf-8")
    except UnicodeDecodeError:
        raw = content.decode("latin-1", errors="replace")
    return normalize_text(raw)


IMAGE_MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


async def extract_text_from_image(content: bytes, ext: str) -> str:
    """Extract resume text from an image using Gemini Vision."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Image resume extraction requires GEMINI_API_KEY in .env."
        )

    mime_type = IMAGE_MIME_TYPES[ext]
    b64_data = base64.b64encode(content).decode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": "Extract all text from this resume image accurately, preserving sections and bullet points."},
                    {"inline_data": {"mime_type": mime_type, "data": b64_data}},
                ]
            }
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            raw = data["candidates"][0]["content"]["parts"][0]["text"]
            return normalize_text(raw)
    except httpx.HTTPStatusError as exc:
        raise ValueError(
            f"Gemini Vision API error ({exc.response.status_code}): Please check that GEMINI_API_KEY in .env is a valid Google AI Studio key (starts with AIza...)."
        ) from exc
    except Exception as exc:
        raise ValueError(f"Failed to extract text from image: {exc}") from exc


async def extract_resume_text(filename: str, content: bytes) -> str:
    """Extract and normalize text from PDF, DOCX, TXT, or image resume bytes."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        text = extract_text_from_pdf(content)
    elif ext == ".docx":
        text = extract_text_from_docx(content)
    elif ext == ".txt":
        text = extract_text_from_txt(content)
    elif ext in IMAGE_MIME_TYPES:
        text = await extract_text_from_image(content, ext)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

    if not text:
        raise ValueError("No readable text could be extracted from the uploaded file.")
    return text
