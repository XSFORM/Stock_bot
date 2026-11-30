"""Parse a receive (purchase) XLSX into rows for the receive-import preview.

Expected input is the owner's own catalog export, e.g.:

    row 1: "Каталог 27.11.2026"            (title, optional)
    row 2: Фото | Артикул | Название | количество | Наценка % | Цена продажи $
    row 3+: <img> | SF-1034S | Sonifer AIR FRYER SF-1034S | 4 | 0 | 41.38

The price column is the purchase price in USD (markup is exported as 0).

Rules agreed with the owner:
  * Model  = brand prefix in lowercase + "-" + suffix in UPPERCASE
             "SF-1034S" -> "sf-1034S",  "SF-9016B" -> "sf-9016B".
             The letter suffix is significant (9016 and 9016B are different
             products) — matching is exact, only case-insensitive.
  * Name   = description without the brand word and without the trailing
             article, in Title Case: "Sonifer AIR FRYER SF-1034S" -> "Air Fryer".
             Only used for NEW products; existing products keep their name.

This module is pure (no DB access) so it can be unit-tested in isolation.
"""
from __future__ import annotations

import io
import re
from typing import Any, Optional

_ARTICLE_HEADERS = ("артикул", "model no.", "model no", "model", "модель")
_NAME_HEADERS = ("название", "наименование", "product description", "description", "ady")
_QTY_HEADERS = ("количество", "кол-во", "qty", "quantity", "sany")
_PRICE_HEADERS = ("цена", "price", "baha")


def _clean(s: Any) -> str:
    if s is None:
        return ""
    return re.sub(r"\s+", " ", str(s).replace("\xa0", " ")).strip()


def _to_float(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = _clean(v).replace(" ", "").replace(",", ".").replace("$", "")
    try:
        return float(s)
    except ValueError:
        return None


def normalize_model(article: str, prefixes: list[str]) -> str:
    """'SF-1034S' + ['sf'] -> 'sf-1034S'. Unknown prefix -> article as-is."""
    art = _clean(article).replace(" ", "")
    if not art:
        return ""
    for p in sorted(prefixes or [], key=len, reverse=True):
        p_clean = p.strip().rstrip("-.")
        if not p_clean:
            continue
        m = re.match(rf"^{re.escape(p_clean)}[-.]?(.+)$", art, flags=re.IGNORECASE)
        if m:
            return f"{p_clean.lower()}-{m.group(1).upper()}"
    return art


def _title_word(w: str) -> str:
    # "AIR" -> "Air", "2IN1" -> "2in1", "USB-C" -> "Usb-C"
    return "-".join(part[:1].upper() + part[1:].lower() if part else part
                    for part in w.split("-"))


def extract_name(description: str, article: str, brand: str) -> str:
    """'Sonifer AIR FRYER SF-1034S' -> 'Air Fryer'."""
    s = _clean(description)
    if not s:
        return ""
    # drop the brand word at the start (chosen brand + "Sonifer" as a safety net)
    for b in {brand.strip(), "Sonifer"}:
        if b:
            s = re.sub(rf"^{re.escape(b)}\b\s*", "", s, flags=re.IGNORECASE)
    # cut at the article: everything after it is packing noise ("SF-2115 MC")
    art = _clean(article)
    if art:
        m = re.search(re.escape(art), s, flags=re.IGNORECASE)
        if m:
            s = s[:m.start()]
    # generic trailing article like "SF-1034S" / "SF1034S"
    s = re.sub(r"\s+[A-Za-z]{1,4}-?\d[\w#/]*$", "", s)
    s = _clean(s)
    return " ".join(_title_word(w) for w in s.split(" "))


def _find_header(ws_rows: list[tuple]) -> tuple[int, dict[str, int]]:
    """Return (header_row_index, {field: col_index}) or (-1, {})."""
    for idx, row in enumerate(ws_rows[:15]):
        cells = [_clean(c).lower() for c in row]
        cols: dict[str, int] = {}
        for ci, c in enumerate(cells):
            if not c:
                continue
            if "article" not in cols and c in _ARTICLE_HEADERS:
                cols["article"] = ci
            elif "name" not in cols and c in _NAME_HEADERS:
                cols["name"] = ci
            elif "qty" not in cols and c in _QTY_HEADERS:
                cols["qty"] = ci
            elif any(c.startswith(h) for h in _PRICE_HEADERS):
                # never take a yuan column — the supplier's raw order has
                # "Price(RMB)"; only the owner's USD export is accepted
                if "rmb" in c or "¥" in c or "cny" in c or "юан" in c:
                    continue
                # prefer a column that mentions $ / usd over e.g. "Price(RMB)"
                if "$" in c or "usd" in c or "price" not in cols:
                    cols["price"] = ci
        if "article" in cols and "qty" in cols and "price" in cols:
            return idx, cols
    return -1, {}


def parse_receive_xlsx(data: bytes, brand: str, prefixes: list[str]) -> dict[str, Any]:
    """Parse XLSX bytes. Returns {"rows": [...], "error": ""}.

    Each row: {line, article, model, description, name, qty, price, price_only}.
    price_only=True when qty is 0: only the purchase price gets updated.
    """
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    except Exception as exc:
        return {"rows": [], "error": f"bad_file: {exc}"}
    try:
        ws = wb.worksheets[0]
        all_rows = [tuple(r) for r in ws.iter_rows(values_only=True)]
    finally:
        try:
            wb.close()
        except Exception:
            pass

    hdr_idx, cols = _find_header(all_rows)
    if hdr_idx < 0:
        return {"rows": [], "error": "header_not_found"}

    out: list[dict[str, Any]] = []
    for ridx in range(hdr_idx + 1, len(all_rows)):
        row = all_rows[ridx]

        def cell(key: str) -> Any:
            ci = cols.get(key)
            return row[ci] if ci is not None and ci < len(row) else None

        article = _clean(cell("article"))
        if not article:
            continue
        qty = _to_float(cell("qty"))
        price = _to_float(cell("price"))
        if qty is None or qty < 0:
            continue
        # qty == 0 → "price only": old stock item whose purchase price is
        # raised (logistics got pricier). No receive line, stock +0.
        price_only = qty == 0
        if price_only and not (price and price > 0):
            continue
        description = _clean(cell("name"))
        out.append({
            "line": ridx + 1,  # 1-based Excel row number
            "article": article,
            "model": normalize_model(article, prefixes),
            "description": description,
            "name": extract_name(description, article, brand),
            "qty": qty,
            "price": round(price or 0.0, 2),
            "price_only": price_only,
        })
    if not out:
        return {"rows": [], "error": "no_rows"}
    return {"rows": out, "error": ""}
