import os
from yt_dlp.utils import sanitize_filename as _yt_sanitize


def sanitize_filename(name: str, max_length: int = 200) -> str:
    try:
        result = _yt_sanitize(name)
        if len(result) > max_length:
            base, ext = os.path.splitext(result)
            result = base[:max_length - len(ext)] + ext
        return result or "unnamed"
    except Exception:
        import uuid
        return f"unnamed_{uuid.uuid4().hex[:8]}"
