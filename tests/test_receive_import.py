"""Receive import from the owner's catalog XLSX + Pocket Catalog barcode binding.

Pins the rules agreed with the owner:
  * model = prefix lowercase + suffix UPPERCASE ("SF-1034S" -> "sf-1034S")
  * a letter suffix is a different product (sf-9016 != sf-9016B)
  * matching is case-insensitive (legacy "sf-2025b" == "sf-2025B")
  * existing products keep their name; new ones get "Air Fryer" style names
  * a yuan-priced supplier order is rejected
  * new products are created without a barcode; binding later never touches
    name/price
"""
from __future__ import annotations

import io
import os
from pathlib import Path

import pytest


def _xlsx(rows, header=("Фото", "Артикул", "Название", "количество", "Наценка %", "Цена продажи $")) -> bytes:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Каталог 27.11.2026"])
    ws.append(list(header))
    for r in rows:
        ws.append([None, *r])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture(scope="function")
def db(tmp_path: Path):
    path = tmp_path / "stock.db"
    os.environ["DB_PATH"] = str(path)
    import app.db.sqlite as _sql
    _sql.DB_PATH = path
    _sql.init_db()
    with _sql._connect() as con:
        con.execute("INSERT OR IGNORE INTO warehouses (code, title) VALUES ('WH1','W')")
        con.execute("INSERT INTO suppliers (name) VALUES ('China')")
        con.execute("INSERT OR IGNORE INTO brands (name) VALUES ('SONIFER')")
        con.execute("INSERT OR IGNORE INTO brand_model_prefixes (brand_name, prefix) VALUES ('SONIFER','sf')")
        con.commit()
    return _sql


def test_parser_names_and_models():
    from app.services.receive_import import parse_receive_xlsx
    data = _xlsx([
        ("SF-1034S", "Sonifer\xa0AIR\xa0FRYER\xa0SF-1034S", 4, 0, 41.38),
        ("SF-9016B", "Sonifer Electric Steam Iron SF-9016B", 30, 0, 12.97),
        ("SF-2115", "Sonifer ELECTRIC KETTLE SF-2115 MC", 24, 0, 11.76),
        ("SF-8197", "Sonifer 2 In 1 FOOD CHOPPER SF-8197", 12, 0, 14.7),
        ("SF-0000", "Sonifer X SF-0000", None, 0, 1),  # empty qty → skipped (0 = price only)
    ])
    res = parse_receive_xlsx(data, "SONIFER", ["sf"])
    assert res["error"] == ""
    got = [(r["model"], r["name"], r["qty"], r["price"]) for r in res["rows"]]
    assert got == [
        ("sf-1034S", "Air Fryer", 4, 41.38),
        ("sf-9016B", "Electric Steam Iron", 30, 12.97),
        ("sf-2115", "Electric Kettle", 24, 11.76),
        ("sf-8197", "2 In 1 Food Chopper", 12, 14.7),
    ]


def test_parser_rejects_yuan_order():
    from app.services.receive_import import parse_receive_xlsx
    data = _xlsx(
        [("SF-1034S", "Sonifer AIR FRYER SF-1034S", 2, 2, 4, 194)],
        header=("Product picture", "Model No.", "Product description", "CTNS", "PCS/CTN", "QTY", "Price(RMB)"),
    )
    assert parse_receive_xlsx(data, "SONIFER", ["sf"])["error"] == "header_not_found"


def test_apply_existing_new_and_suffix(db):
    sql = db
    sql.add_product_simple("SONIFER", "sf-2120", "Electric Kettle Set", "6942302802293", "", 20.9)
    sql.add_product_simple("SONIFER", "sf-9016", "Steam Iron", "111", "", 12.5)
    sql.add_product_simple("SONIFER", "sf-2025b", "Electric Kettle", "", "", 9.5)
    ok, _, inv = sql.receive_invoice_start("", "WH1", "", supplier_id=1)
    assert ok

    rows = [
        {"model": "sf-2120", "name": "Electric Kettle", "qty": 6, "price": 22.27},
        {"model": "sf-9016B", "name": "Electric Steam Iron", "qty": 30, "price": 12.97},
        {"model": "sf-2025B", "name": "Electric Kettle", "qty": 24, "price": 9.79},
        {"model": "sf-1034S", "name": "Air Fryer", "qty": 4, "price": 41.38},
    ]
    info = sql.receive_import_classify(inv, "SONIFER", [r["model"] for r in rows])
    assert info["sf-2120"]["id"] and info["sf-2025b"]["id"]
    assert "id" not in info["sf-9016b"] and "id" not in info["sf-1034s"]

    ok, err, stats = sql.receive_import_apply(inv, "SONIFER", rows)
    assert ok, err
    assert stats == {"lines": 4, "created": 2, "existing": 2, "prices": 0}

    # existing name kept, price updated
    p = sql.find_product_by_brand_model("SONIFER", "SF-2120")
    assert p["name"] == "Electric Kettle Set" and p["purchase_price"] == 22.27
    # 9016 untouched, 9016B is a separate new product without barcode
    p9016 = sql.find_product_by_brand_model("SONIFER", "sf-9016")
    p9016b = sql.find_product_by_brand_model("SONIFER", "sf-9016B")
    assert p9016["id"] != p9016b["id"] and p9016["purchase_price"] == 12.5
    assert p9016b["model"] == "sf-9016B" and p9016b["barcode"] == ""
    # legacy lowercase not duplicated
    with sql._connect() as con:
        n = con.execute("SELECT COUNT(*) FROM products WHERE lower(model) = 'sf-2025b'").fetchone()[0]
    assert n == 1
    # second import of the same file is flagged
    info2 = sql.receive_import_classify(inv, "SONIFER", ["sf-1034S"])
    assert info2["sf-1034s"]["in_invoice"] is True
    # stock only after finish
    assert sql.get_stock_qty("WH1", p9016b["id"]) == 0
    assert sql.receive_invoice_finish(inv)[0]
    assert sql.get_stock_qty("WH1", p9016b["id"]) == 30


def test_attach_barcode(db):
    sql = db
    ok, _, inv = sql.receive_invoice_start("", "WH1", "", supplier_id=1)
    sql.receive_import_apply(inv, "SONIFER", [{"model": "sf-1034S", "name": "Air Fryer", "qty": 4, "price": 41.38}])
    sql.add_product_simple("SONIFER", "sf-2120", "Electric Kettle Set", "6942302802293", "", 20.9)
    p = sql.find_product_by_brand_model("sonifer", "SF-1034s")

    ok, err, prod = sql.attach_barcode_to_product(p["id"], "690000001")
    assert ok and prod["model"] == "sf-1034S" and prod["name"] == "Air Fryer" and prod["purchase_price"] == 41.38
    assert sql.get_product_by_barcode_for_scan("690000001")["id"] == p["id"]
    # barcode of another product
    assert sql.attach_barcode_to_product(p["id"], "6942302802293")[1] == "barcode_exists"
    # already has a different barcode → explicit replace required
    assert sql.attach_barcode_to_product(p["id"], "690000002")[1] == "has_other_barcode"
    assert sql.attach_barcode_to_product(p["id"], "690000002", replace=True)[0]


def test_qty_zero_updates_price_only(db):
    """qty 0 rows: purchase price raised, stock +0, no receive line."""
    from app.services.receive_import import parse_receive_xlsx
    sql = db
    sql.add_product_simple("SONIFER", "sf-2079", "Electric Kettle", "222", "", 7.90)
    pid = sql.find_product_by_brand_model("SONIFER", "sf-2079")["id"]
    with sql._connect() as con:
        con.execute("INSERT INTO stock (warehouse_code, product_id, qty) VALUES ('WH1', ?, 5)", (pid,))
        con.commit()

    data = _xlsx([
        ("SF-1034S", "Sonifer AIR FRYER SF-1034S", 4, 0, 41.38),
        ("SF-2079", "Sonifer ELECTRIC KETTLE SF-2079", 0, 0, 8.46),
        ("SF-0001", "Sonifer X SF-0001", 0, 0, 0),  # qty 0 and no price → skipped
    ])
    rows = parse_receive_xlsx(data, "SONIFER", ["sf"])["rows"]
    assert [(r["model"], r["price_only"]) for r in rows] == [("sf-1034S", False), ("sf-2079", True)]

    ok, _, inv = sql.receive_invoice_start("", "WH1", "", supplier_id=1)
    ok, err, stats = sql.receive_import_apply(inv, "SONIFER", [
        {"model": r["model"], "name": r["name"], "qty": r["qty"], "price": r["price"]} for r in rows
    ])
    assert ok, err
    assert stats == {"lines": 1, "created": 1, "existing": 0, "prices": 1}
    p = sql.find_product_by_brand_model("SONIFER", "sf-2079")
    assert p["purchase_price"] == 8.46 and p["name"] == "Electric Kettle" and p["barcode"] == "222"
    items = sql.receive_invoice_get_items(inv)
    assert [i["model"] for i in items] == ["sf-1034S"]       # no 0-qty line
    assert sql.receive_invoice_finish(inv)[0]
    assert sql.get_stock_qty("WH1", pid) == 5                # stock +0


def test_similar_model_suggested_not_merged(db):
    """sf-8192S in the file, sf-8192 in the base: suggested, never auto-merged."""
    sql = db
    sql.add_product_simple("SONIFER", "sf-8192", "Hand Blender set 7in1", "333", "", 15.83)
    sql.add_product_simple("SONIFER", "sf-9016", "Steam Iron", "111", "", 12.5)
    ok, _, inv = sql.receive_invoice_start("", "WH1", "", supplier_id=1)
    info = sql.receive_import_classify(inv, "SONIFER", ["sf-8192S", "sf-9016B", "sf-1034S"])
    assert "id" not in info["sf-8192s"]
    assert [s["model"] for s in info["sf-8192s"]["similar"]] == ["sf-8192"]
    assert [s["model"] for s in info["sf-9016b"]["similar"]] == ["sf-9016"]
    assert info["sf-1034s"]["similar"] == []
    # the owner picks "= sf-8192" → the route sends model sf-8192 → price only
    ok, err, stats = sql.receive_import_apply(inv, "SONIFER", [
        {"model": "sf-8192", "name": "7 In 1 Hand Blender Set", "qty": 0, "price": 16.77},
    ])
    assert ok and stats["prices"] == 1 and stats["created"] == 0
    p = sql.find_product_by_brand_model("SONIFER", "sf-8192")
    assert p["purchase_price"] == 16.77 and p["name"] == "Hand Blender set 7in1"
    assert sql.find_product_by_brand_model("SONIFER", "sf-8192S") is None
