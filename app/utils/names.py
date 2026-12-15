"""Product-name helpers for client-facing documents.

Product names in the base are "Русский (English)", e.g.
"Блендер ручной (Hand Blender)". On invoices sent to clients the English
part only makes the table overflow, so it is dropped there — the full name
stays in the base for search, stock, Pocket Price and receive documents.
"""
from __future__ import annotations

import re

# trailing "(...)" with no Cyrillic inside — English or Turkish ("Isıtıcı")
_TRAILING_LATIN_PARENS = re.compile(r"\s*\([^()А-Яа-яЁё]+\)\s*$")
_CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def invoice_name(name: str) -> str:
    """'Блендер ручной (Hand Blender)' -> 'Блендер ручной'.

    Only strips when what remains still contains Cyrillic, so an English-only
    name like 'Air Fryer (2pcs)' or a name without brackets is left alone.
    """
    s = (name or "").strip()
    m = _TRAILING_LATIN_PARENS.search(s)
    if not m:
        return s
    head = s[: m.start()].rstrip(" ,")
    return head if _CYRILLIC.search(head) else s
