"""Shrink background images so pages load fast on a slow connection."""
from __future__ import annotations

from pathlib import Path


def optimize_jpeg(path: Path, max_side: int = 1920, quality: int = 72) -> tuple[int, int]:
    """Re-encode an image in place as a progressive JPEG, at most max_side px.

    Keeps the original if the result would not be smaller. Returns
    (bytes_before, bytes_after). Never raises — on any error the file is left
    untouched and (size, size) is returned.
    """
    path = Path(path)
    try:
        before = path.stat().st_size
    except OSError:
        return 0, 0
    try:
        from PIL import Image

        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((max_side, max_side))
            tmp = path.with_suffix(".opt.jpg")
            im.save(tmp, "JPEG", quality=quality, optimize=True, progressive=True)
        after = tmp.stat().st_size
        if after < before:
            tmp.replace(path)
            return before, after
        tmp.unlink(missing_ok=True)
        return before, before
    except Exception:
        return before, before
