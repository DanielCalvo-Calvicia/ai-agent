import json
from typing import Any, Mapping, Tuple

PREVIEW_MARGIN = 120            # bytes kept free for the marker around the preview


def serialized_size(content: Any) -> int:
    """How many bytes the content takes written as JSON."""
    return len(json.dumps(content, default=str, ensure_ascii=False).encode("utf-8"))


def cut_data(event_data: Mapping[str, Any], limit_bytes: int) -> Tuple[Mapping[str, Any], bool]:
    """The data when it fits `limit_bytes` written as JSON; otherwise a marker (`truncated`, the size it had and a preview of its first characters) that fits, and True."""
    size = serialized_size(event_data)
    if size <= limit_bytes:
        return event_data, False
    text = json.dumps(event_data, default=str, ensure_ascii=False)
    preview_length = max(0, limit_bytes - PREVIEW_MARGIN)
    marker = {
        "truncated": True,
        "bytes_before": size,
        "preview": text[:preview_length],
    }
    return marker, True
