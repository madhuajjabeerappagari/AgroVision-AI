"""Image validation and safe storage utilities for uploaded leaf photographs."""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

from backend.app.config import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}


async def validate_and_save_leaf_image(upload: UploadFile) -> Tuple[str, Path, Image.Image]:
    """Validate uploaded leaf image format, integrity, and size, then save as RGB JPEG/PNG."""
    filename = upload.filename or ""
    ext = Path(filename).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file format '{ext or 'unknown'}'. "
                "Please upload a leaf image in JPG, JPEG, PNG, or WEBP format."
            ),
        )

    if upload.content_type and upload.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported MIME type '{upload.content_type}'. "
                "Only JPG, PNG, and WEBP images are accepted."
            ),
        )

    raw_bytes = await upload.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as verify_img:
            verify_img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            rgb_img = img.convert("RGB")
            if rgb_img.width < 32 or rgb_img.height < 32:
                raise HTTPException(
                    status_code=400,
                    detail="Image resolution is too small (minimum 32x32 pixels required).",
                )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid or corrupted image file: {exc}",
        ) from exc

    saved_name = f"leaf_{uuid.uuid4().hex}.jpg"
    saved_path = settings.upload_dir_resolved / saved_name
    rgb_img.save(saved_path, format="JPEG", quality=92)
    return saved_name, saved_path, rgb_img
