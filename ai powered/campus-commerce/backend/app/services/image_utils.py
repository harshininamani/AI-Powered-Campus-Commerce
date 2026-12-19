"""Shared image validation and extension resolution for product and profile uploads."""

from fastapi import HTTPException
import os

ALLOWED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".jfif",
    ".avif",
    ".bmp",
    ".svg",
    ".ico",
    ".heic",
    ".heif",
    ".tif",
    ".tiff",
}

CONTENT_TYPE_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/pjpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/avif": ".avif",
    "image/bmp": ".bmp",
    "image/svg+xml": ".svg",
    "image/x-icon": ".ico",
    "image/heic": ".heic",
    "image/heif": ".heif",
    "image/tiff": ".tiff",
}


def resolve_image_extension(filename: str | None, content_type: str | None, content_bytes: bytes = b"") -> str:
    """Resolve and validate a safe image file extension from filename, MIME type, or file header bytes."""
    clean_name = (filename or "").split("?")[0].strip()
    ext = os.path.splitext(clean_name)[1].lower()
    if ext in ALLOWED_IMAGE_EXTENSIONS:
        return ".jpg" if ext == ".jfif" else ext

    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype in CONTENT_TYPE_TO_EXT:
        return CONTENT_TYPE_TO_EXT[ctype]
    if ctype.startswith("image/"):
        return ".jpg"

    head = content_bytes[:64]
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if head.startswith(b"RIFF") and b"WEBP" in head[:16]:
        return ".webp"
    if head.startswith(b"BM"):
        return ".bmp"
    if b"ftypavif" in head:
        return ".avif"
    if b"ftypheic" in head or b"ftypheif" in head:
        return ".heic"
    if b"<svg" in head.lower():
        return ".svg"

    raise HTTPException(
        status_code=400,
        detail="Unsupported image format. Please upload JPG, JPEG, PNG, WEBP, AVIF, JFIF, GIF, or BMP.",
    )
