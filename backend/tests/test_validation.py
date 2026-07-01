"""Unit: валидация загружаемых файлов."""

import io

import pytest
from fastapi import HTTPException, UploadFile

from app.storage.validation import DOCUMENT_TYPES, IMAGE_TYPES, read_validated


def make_upload(filename: str, content_type: str, data: bytes) -> UploadFile:
    return UploadFile(file=io.BytesIO(data), filename=filename, headers={"content-type": content_type})


async def test_executable_extension_rejected():
    upload = make_upload("virus.exe", "application/pdf", b"MZ...")
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert exc.value.status_code == 400
    assert ".exe" in exc.value.detail


async def test_script_extensions_rejected():
    for ext in ("bat", "js", "sh", "ps1"):
        upload = make_upload(f"file.{ext}", "application/pdf", b"data")
        with pytest.raises(HTTPException):
            await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)


async def test_mismatched_extension_rejected():
    upload = make_upload("doc.pdf.png", "application/pdf", b"%PDF-")
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert exc.value.status_code == 400


async def test_oversized_file_rejected():
    upload = make_upload("big.pdf", "application/pdf", b"x" * (2 * 1024 * 1024))
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=1)
    assert exc.value.status_code == 413


async def test_svg_with_script_rejected():
    upload = make_upload("logo.svg", "image/svg+xml", b"<svg><script>alert(1)</script></svg>")
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=IMAGE_TYPES, max_mb=5)
    assert "SVG" in exc.value.detail


async def test_valid_pdf_accepted():
    upload = make_upload("protocol.pdf", "application/pdf", b"%PDF-1.4 data")
    data, content_type, filename = await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert data.startswith(b"%PDF")
    assert content_type == "application/pdf"
    assert filename == "protocol.pdf"


async def test_spoofed_content_type_rejected_by_signature():
    """Расширение и MIME выдают за PDF, но байты — не PDF: режем по сигнатуре."""
    upload = make_upload("evil.pdf", "application/pdf", b"GIF89a not a pdf at all")
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert exc.value.status_code == 400
    assert "не соответствует" in exc.value.detail


async def test_valid_docx_accepted_by_zip_signature():
    docx = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    upload = make_upload("doc.docx", docx, b"PK\x03\x04rest-of-zip")
    data, content_type, _ = await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert content_type == docx
    assert data.startswith(b"PK")


async def test_fake_docx_without_zip_signature_rejected():
    docx = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    upload = make_upload("doc.docx", docx, b"not a zip file")
    with pytest.raises(HTTPException) as exc:
        await read_validated(upload, allowed=DOCUMENT_TYPES, max_mb=5)
    assert exc.value.status_code == 400


async def test_valid_png_accepted_by_signature():
    upload = make_upload("logo.png", "image/png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
    data, content_type, _ = await read_validated(upload, allowed=IMAGE_TYPES, max_mb=5)
    assert content_type == "image/png"
    assert data.startswith(b"\x89PNG")
