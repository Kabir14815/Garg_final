"""Azure Blob Storage for Garg Jewellers product images."""
from __future__ import annotations

import re
import sys
import uuid
from pathlib import Path

_backend_dir = Path(__file__).resolve().parent.parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

try:
    import config as storage_config
except ImportError:
    storage_config = None

_SAFE_STEM = re.compile(r"[^a-zA-Z0-9._-]+")
_CONTENT_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def _setting(name: str, default: str = "") -> str:
    if storage_config is None:
        return default
    value = getattr(storage_config, name, default)
    return str(value or "").strip() or default


def azure_configured() -> bool:
    return bool(_setting("AZURE_STORAGE_CONNECTION_STRING"))


def garg_container_name() -> str:
    return _setting("AZURE_STORAGE_CONTAINER_GARG", "gargjewellers")


def blob_name_for(original_filename: str, suffix: str) -> str:
    stem = Path(original_filename or "").stem
    safe = _SAFE_STEM.sub("_", stem).strip("._-") or "image"
    safe = safe[:60]
    return f"gargjewellers_{safe}_{uuid.uuid4().hex[:12]}{suffix}"


def upload_product_image_bytes(data: bytes, original_filename: str, suffix: str) -> str:
    """Upload image bytes and return the public blob URL."""
    from azure.core.exceptions import ResourceExistsError
    from azure.storage.blob import BlobServiceClient, ContentSettings

    conn = _setting("AZURE_STORAGE_CONNECTION_STRING")
    if not conn:
        raise RuntimeError("Azure storage is not set in backend/config.py")

    container_name = garg_container_name()
    service = BlobServiceClient.from_connection_string(conn)
    container = service.get_container_client(container_name)
    try:
        container.create_container(public_access="blob")
    except ResourceExistsError:
        pass

    blob_name = blob_name_for(original_filename, suffix)
    blob = container.get_blob_client(blob_name)
    blob.upload_blob(
        data,
        overwrite=True,
        content_settings=ContentSettings(
            content_type=_CONTENT_TYPES.get(suffix, "application/octet-stream"),
            cache_control="public, max-age=31536000",
        ),
    )
    return blob.url
