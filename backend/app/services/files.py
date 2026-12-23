from pathlib import Path
import hashlib
import uuid
from io import BytesIO
from fastapi import UploadFile, HTTPException
from app.core.config import settings

ALLOWED = {'.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg'}


def safe_suffix(name: str) -> str:
    return Path(name).suffix.lower()


def store_upload(file: UploadFile, user_id: int):
    suffix = safe_suffix(file.filename or '')
    if suffix not in ALLOWED:
        raise HTTPException(400, 'Unsupported file type')
    data = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, 'File too large')
    root = Path(settings.storage_dir) / str(user_id)
    root.mkdir(parents=True, exist_ok=True)
    stored = f'{uuid.uuid4().hex}{suffix}'
    path = root / stored
    path.write_bytes(data)
    return path, hashlib.sha256(data).hexdigest(), len(data)


def _ocr_image(image) -> str:
    import pytesseract
    # Ukrainian + English work in the Docker image. If a local installation lacks
    # ukr data, Tesseract may raise and the caller records the extraction failure.
    try:
        return pytesseract.image_to_string(image, lang='ukr+eng')
    except Exception:
        return pytesseract.image_to_string(image)


def _extract_pdf(path: Path) -> str:
    import fitz
    from PIL import Image

    doc = fitz.open(path)
    embedded = '\n'.join(page.get_text() for page in doc).strip()
    # A normal digital report usually has much more than a few dozen characters.
    if len(embedded) >= 80:
        return embedded

    # Scanned PDF fallback. Cap pages to keep local uploads predictable.
    ocr_pages: list[str] = []
    for page in list(doc)[:10]:
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
        ocr_pages.append(_ocr_image(image))
    return '\n'.join(ocr_pages).strip()


def extract_text(path: Path) -> tuple[str, str, str | None]:
    suffix = path.suffix.lower()
    try:
        if suffix == '.txt':
            return path.read_text(encoding='utf-8', errors='ignore'), 'done', None
        if suffix == '.pdf':
            return _extract_pdf(path), 'done', None
        if suffix == '.docx':
            from docx import Document as DocxDocument
            d = DocxDocument(path)
            parts = [p.text for p in d.paragraphs if p.text.strip()]
            for table in d.tables:
                for row in table.rows:
                    parts.append('\t'.join(cell.text.strip() for cell in row.cells))
            return '\n'.join(parts), 'done', None
        if suffix in {'.png', '.jpg', '.jpeg'}:
            from PIL import Image
            return _ocr_image(Image.open(path)), 'done', None
        return '', 'unsupported', 'Unsupported extraction type'
    except Exception as e:
        return '', 'failed', str(e)[:500]
