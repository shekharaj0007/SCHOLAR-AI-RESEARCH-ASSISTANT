"""
PDF text extraction. Kept intentionally simple (pypdf, page-by-page) so it
has no system dependencies (no poppler/tesseract). Good enough for
text-native academic PDFs; scanned/image-only PDFs are a known gap noted
in the README for a future OCR pass.
"""
from pypdf import PdfReader
import io


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, int]:
    """Returns (full_text, page_count)."""
    reader = PdfReader(io.BytesIO(file_bytes))
    page_count = len(reader.pages)
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages_text.append(f"\n\n[Page {i + 1}]\n{text}")
    full_text = "".join(pages_text).strip()
    return full_text, page_count


def truncate_for_model(text: str, max_chars: int = 150_000) -> str:
    """Guard against extremely long papers blowing the context window.
    150k chars is a rough, conservative stand-in for a token budget."""
    if len(text) <= max_chars:
        return text
    head = text[: int(max_chars * 0.7)]
    tail = text[-int(max_chars * 0.3):]
    return head + "\n\n[... middle of document truncated ...]\n\n" + tail
