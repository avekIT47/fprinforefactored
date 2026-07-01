"""Извлечение текста из протоколов/документов для поисковой индексации.

PDF -> pypdf, XLSX -> openpyxl, legacy XLS -> xlrd. Если извлечь не удалось —
возвращаем None, файл сохраняется, text_index_status помечается failed.

Не покрыты: legacy .doc (нужны нативные antiword/textract) и сканы-PDF без
текстового слоя (нужен OCR) — для них вернётся None (failed), файл доступен.
"""

import io

from openpyxl import load_workbook
from pypdf import PdfReader

from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_CHARS = 200_000


def extract_text(data: bytes, content_type: str, filename: str) -> str | None:
    name = filename.lower()
    try:
        if content_type == "application/pdf" or name.endswith(".pdf"):
            return _from_pdf(data)
        if name.endswith((".xlsx", ".xlsm")) or "spreadsheetml" in content_type:
            return _from_xlsx(data)
        if name.endswith(".xls") or content_type == "application/vnd.ms-excel":
            return _from_xls(data)
    except Exception as exc:  # noqa: BLE001
        logger.warning("text_extraction_failed", filename=filename, error=str(exc))
        return None
    return None


def _from_pdf(data: bytes) -> str | None:
    reader = PdfReader(io.BytesIO(data))
    chunks: list[str] = []
    total = 0
    for page in reader.pages:
        text = page.extract_text() or ""
        if text:
            chunks.append(text)
            total += len(text)
            if total > MAX_CHARS:
                break
    result = "\n".join(chunks).strip()
    return result[:MAX_CHARS] or None


def _from_xlsx(data: bytes) -> str | None:
    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    chunks: list[str] = []
    total = 0
    try:
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) for c in row if c is not None]
                if cells:
                    line = " ".join(cells)
                    chunks.append(line)
                    total += len(line)
                    if total > MAX_CHARS:
                        break
            if total > MAX_CHARS:
                break
    finally:
        workbook.close()
    result = "\n".join(chunks).strip()
    return result[:MAX_CHARS] or None


def _from_xls(data: bytes) -> str | None:
    import xlrd  # ленивый импорт: используется только для legacy .xls

    book = xlrd.open_workbook(file_contents=data)
    chunks: list[str] = []
    total = 0
    for sheet in book.sheets():
        for row_idx in range(sheet.nrows):
            cells = [str(c) for c in sheet.row_values(row_idx) if c not in ("", None)]
            if cells:
                line = " ".join(cells)
                chunks.append(line)
                total += len(line)
                if total > MAX_CHARS:
                    break
        if total > MAX_CHARS:
            break
    result = "\n".join(chunks).strip()
    return result[:MAX_CHARS] or None
