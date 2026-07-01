"""Превью логотипов (PNG 128x128, сохраняем пропорции). SVG не растрируем."""

import io

from PIL import Image

THUMB_SIZE = (128, 128)


def make_thumbnail(data: bytes, content_type: str) -> bytes | None:
    if content_type == "image/svg+xml":
        return None
    try:
        image = Image.open(io.BytesIO(data))
        image.thumbnail(THUMB_SIZE)
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA")
        out = io.BytesIO()
        image.save(out, format="PNG", optimize=True)
        return out.getvalue()
    except Exception:  # noqa: BLE001 — битое изображение не должно ронять загрузку
        return None
