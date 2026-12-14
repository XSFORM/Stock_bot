"""One-off: rename products to "Русский (English)" (approved 2026-12-14).

Run on the server from /opt/stock_bot:
    python3 tools/rename_products_ru.py          # dry run — shows what will change
    python3 tools/rename_products_ru.py --apply  # backup + rename

Only products.name is changed. A row is updated only if its current model and
name are still the ones from the 2026-12-14 backup, so a manual edit made
since then is never overwritten (it is reported as skipped). Prices, stock,
barcodes and models are untouched. Before applying, a full copy of the DB is
saved next to it as stock_before_rename_ru_<timestamp>.db.
"""
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DB_PATH", str(ROOT / "data" / "stock.db")))

# [product_id, model, current name (guard), new name]
RENAMES = [
 [
  201,
  "sf-1034S",
  "Air Fryer",
  "Аэрогриль (Air Fryer)"
 ],
 [
  68,
  "sf-1040S",
  "Air Fryer",
  "Аэрогриль (Air Fryer)"
 ],
 [
  10,
  "sf-1042",
  "Air Fryer",
  "Аэрогриль (Air Fryer)"
 ],
 [
  42,
  "sf-1047",
  "Air Fryer",
  "Аэрогриль (Air Fryer)"
 ],
 [
  188,
  "sf-1053",
  "Air Fryer",
  "Аэрогриль (Air Fryer)"
 ],
 [
  37,
  "sf-8041",
  "Blender",
  "Блендер (Blender)"
 ],
 [
  112,
  "sf-8202",
  "Blender",
  "Блендер (Blender)"
 ],
 [
  244,
  "sf-8147",
  "2 In 1 Blender",
  "Блендер 2в1 (2in1 Blender)"
 ],
 [
  130,
  "sf-8157S",
  "2in1 Blender",
  "Блендер 2в1 (2in1 Blender)"
 ],
 [
  97,
  "sf-8182",
  "2in1 Blender",
  "Блендер 2в1 (2in1 Blender)"
 ],
 [
  175,
  "sf-8224",
  "Portable Blender",
  "Блендер портативный (Portable Blender)"
 ],
 [
  32,
  "sf-8030",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  105,
  "sf-8054S",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  4,
  "sf-8104",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  144,
  "sf-8141",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  180,
  "sf-8152S",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  243,
  "sf-8153S",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  117,
  "sf-8178",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  1,
  "sf-8179",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  40,
  "sf-8181",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  18,
  "sf-8185",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  109,
  "sf-8207",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  128,
  "sf-8222",
  "Hand Blender",
  "Блендер ручной (Hand Blender)"
 ],
 [
  171,
  "sf-8013",
  "3in1 Hand Blender Set",
  "Блендер ручной 3в1, набор (3in1 Hand Blender Set)"
 ],
 [
  54,
  "sf-8172",
  "Hand Blender set 4in1",
  "Блендер ручной 4в1, набор (Hand Blender Set 4in1)"
 ],
 [
  11,
  "sf-8192S",
  "Hand Blender set 7in1",
  "Блендер ручной 7в1, набор (Hand Blender Set 7in1)"
 ],
 [
  152,
  "sf-8081",
  "Hand Blender Set",
  "Блендер ручной, набор (Hand Blender Set)"
 ],
 [
  90,
  "sf-8053",
  "Super Blender",
  "Блендер стационарный (Super Blender)"
 ],
 [
  124,
  "sf-8160",
  "Super Blender",
  "Блендер стационарный (Super Blender)"
 ],
 [
  20,
  "sf-8199",
  "Super Blender",
  "Блендер стационарный (Super Blender)"
 ],
 [
  190,
  "sf-8173",
  "Portable Blender Cup",
  "Блендер-бутылка портативный (Portable Blender Cup)"
 ],
 [
  189,
  "sf-8175",
  "Portable Blender Cup",
  "Блендер-бутылка портативный (Portable Blender Cup)"
 ],
 [
  28,
  "sf-3062",
  "Crepe Maker",
  "Блинница (Crepe Maker)"
 ],
 [
  136,
  "sf-6072",
  "Crepe Maker",
  "Блинница (Crepe Maker)"
 ],
 [
  125,
  "sf-1511",
  "Vacuum Sealer",
  "Вакуумный упаковщик (Vacuum Sealer)"
 ],
 [
  157,
  "sf-6034",
  "Ice Cone Maker",
  "Вафельница для рожков (Ice Cone Maker)"
 ],
 [
  122,
  "sf-6094",
  "Ice Cone Maker",
  "Вафельница для рожков (Ice Cone Maker)"
 ],
 [
  141,
  "sf-9563",
  "Hair Straightener",
  "Выпрямитель для волос (Hair Straightener)"
 ],
 [
  255,
  "sf-9575",
  "Hair Straightener",
  "Выпрямитель для волос (Hair Straightener)"
 ],
 [
  256,
  "sf-9615",
  "Hair Straightener",
  "Выпрямитель для волос (Hair Straightener)"
 ],
 [
  96,
  "sf-9720",
  "Hair Straightener",
  "Выпрямитель для волос (Hair Straightener)"
 ],
 [
  38,
  "sf-8077",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  30,
  "sf-8105",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  41,
  "sf-8107",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  60,
  "sf-8116",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  91,
  "sf-8121",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  119,
  "sf-8123",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  106,
  "sf-8186",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  120,
  "sf-8187",
  "Food Chopper",
  "Измельчитель (Food Chopper)"
 ],
 [
  242,
  "sf-8197",
  "2 In 1 Food Chopper",
  "Измельчитель 2в1 (2in1 Food Chopper)"
 ],
 [
  229,
  "sf-8218",
  "Electric Milk Frother",
  "Капучинатор (Electric Milk Frother)"
 ],
 [
  82,
  "sf-3541",
  "Coffee Maker",
  "Кофеварка (Coffee Maker)"
 ],
 [
  88,
  "sf-3574",
  "Espresso Coffee Maker",
  "Кофеварка эспрессо (Espresso Coffee Maker)"
 ],
 [
  226,
  "sf-3599",
  "Espresso Coffee Maker",
  "Кофеварка эспрессо (Espresso Coffee Maker)"
 ],
 [
  227,
  "sf-3606",
  "Espresso Coffee Maker",
  "Кофеварка эспрессо (Espresso Coffee Maker)"
 ],
 [
  118,
  "sf-3579",
  "4in1 Capsule Coffee machine",
  "Кофемашина капсульная 4в1 (4in1 Capsule Coffee Machine)"
 ],
 [
  110,
  "sf-3587",
  "Espresso Coffee Machine",
  "Кофемашина эспрессо (Espresso Coffee Machine)"
 ],
 [
  228,
  "sf-3624",
  "Espresso Coffee Machine",
  "Кофемашина эспрессо (Espresso Coffee Machine)"
 ],
 [
  187,
  "sf-3629",
  "Espresso Coffee Machine",
  "Кофемашина эспрессо (Espresso Coffee Machine)"
 ],
 [
  75,
  "sf-3543",
  "Coffee Grinder",
  "Кофемолка (Coffee Grinder)"
 ],
 [
  139,
  "sf-3567",
  "Coffee Grinder",
  "Кофемолка (Coffee Grinder)"
 ],
 [
  138,
  "sf-3602",
  "Coffee Grinder",
  "Кофемолка (Coffee Grinder)"
 ],
 [
  81,
  "sf-3578",
  "Grinder Machine",
  "Кофемолка стационарная (Grinder Machine)"
 ],
 [
  150,
  "sf-3552",
  "2in1 coffee grinder",
  "Кофемолка 2в1 (2in1 Coffee Grinder)"
 ],
 [
  77,
  "sf-6525",
  "Ice Maker",
  "Льдогенератор (Ice Maker)"
 ],
 [
  168,
  "sf-6536",
  "Oil Filled Radiator",
  "Масляный радиатор (Oil Filled Radiator)"
 ],
 [
  115,
  "sf-9555",
  "Hair Clipper",
  "Машинка для стрижки (Hair Clipper)"
 ],
 [
  173,
  "sf-9722",
  "Lint Remover",
  "Машинка для удаления катышков (Lint Remover)"
 ],
 [
  5,
  "sf-1934",
  "Measure Spoon",
  "Мерная ложка-весы (Measure Spoon)"
 ],
 [
  230,
  "sf-4049",
  "Microwave Oven",
  "Микроволновая печь (Microwave Oven)"
 ],
 [
  56,
  "sf-4050",
  "Microwave Oven",
  "Микроволновая печь (Microwave Oven)"
 ],
 [
  231,
  "sf-4056",
  "Microwave Oven",
  "Микроволновая печь (Microwave Oven)"
 ],
 [
  232,
  "sf-4057",
  "Microwave Oven",
  "Микроволновая печь (Microwave Oven)"
 ],
 [
  61,
  "sf-7032",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  240,
  "sf-7037",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  21,
  "sf-8064",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  22,
  "sf-8066",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  62,
  "sf-8082",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  7,
  "sf-8083",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  2,
  "sf-8161",
  "Stand Mixer",
  "Тестомешалка (Dough Mixer)"
 ],
 [
  129,
  "sf-8213",
  "Stand Mixer",
  "Миксер планетарный (Stand Mixer)"
 ],
 [
  241,
  "sf-8227",
  "Stand Mixer",
  "Тестомешалка (Dough Mixer)"
 ],
 [
  158,
  "sf-7002",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  236,
  "sf-7012",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  237,
  "sf-7017",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  50,
  "sf-7023",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  35,
  "sf-7034A",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  79,
  "sf-7034C",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  103,
  "sf-7038A",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  149,
  "sf-7041",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  238,
  "sf-7042",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  239,
  "sf-7043A",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  9,
  "sf-7077",
  "Hand Mixer",
  "Миксер ручной (Hand Mixer)"
 ],
 [
  74,
  "sf-8204",
  "Hand Mixer Set",
  "Миксер ручной, набор (Hand Mixer Set)"
 ],
 [
  78,
  "sf-6541",
  "Soft Ice Cream Maker",
  "Мороженица (Soft Ice Cream Maker)"
 ],
 [
  46,
  "sf-5001",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  182,
  "sf-5002",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  84,
  "sf-5006",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  23,
  "sf-5014",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  73,
  "sf-5029",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  200,
  "sf-5037",
  "Meat Grinder",
  "Мясорубка (Meat Grinder)"
 ],
 [
  169,
  "km-2760",
  "Electrikli Isitici",
  "Обогреватель электрический (Elektrikli Isıtıcı)"
 ],
 [
  167,
  "SK-670",
  "Omelet Stick",
  "Омлетница (Omelet Stick)"
 ],
 [
  252,
  "sf-9040",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  33,
  "sf-9055",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  253,
  "sf-9087",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  147,
  "sf-9152A",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  116,
  "sf-9152B",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  254,
  "sf-9175",
  "Garment Steamer",
  "Отпариватель (Garment Steamer)"
 ],
 [
  45,
  "sf-9107",
  "Travel Steamer",
  "Отпариватель дорожный (Travel Steamer)"
 ],
 [
  140,
  "sf-9124",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  251,
  "sf-9125S",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  99,
  "sf-9132A",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  215,
  "sf-9132B",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  151,
  "sf-9151C",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  191,
  "sf-9154B",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  142,
  "sf-9158",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  199,
  "sf-9167",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  178,
  "sf-9170C",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  174,
  "sf-9172",
  "Handheld Steam Brush",
  "Отпариватель ручной (Handheld Steam Brush)"
 ],
 [
  6,
  "sf-9053",
  "Electric Steam Station",
  "Парогенератор (Electric Steam Station)"
 ],
 [
  65,
  "sf-9112",
  "Electric Steam Station",
  "Парогенератор (Electric Steam Station)"
 ],
 [
  13,
  "sf-2262",
  "Steam Cleaner",
  "Пароочиститель (Steam Cleaner)"
 ],
 [
  93,
  "sf-9585",
  "Hair Curling Iron",
  "Плойка (Hair Curling Iron)"
 ],
 [
  257,
  "sf-9678",
  "Hair Curling Iron",
  "Плойка (Hair Curling Iron)"
 ],
 [
  137,
  "sf-9778",
  "Hair Curling Iron",
  "Плойка (Hair Curling Iron)"
 ],
 [
  259,
  "sf-9784A",
  "Hair Curling Iron",
  "Плойка (Hair Curling Iron)"
 ],
 [
  166,
  "BA-427",
  "Glamour Curls",
  "Плойка автоматическая для завивки (Glamour Curls)"
 ],
 [
  258,
  "sf-9644",
  "Automatic Hair Crimper",
  "Автоматические щипцы для волос (Automatic Hair Crimper)"
 ],
 [
  16,
  "sf-2220",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  29,
  "sf-2226",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  86,
  "sf-2250",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  15,
  "sf-2259",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  194,
  "sf-2270",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  17,
  "sf-2272",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  176,
  "sf-2273",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  146,
  "sf-2279",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  63,
  "sf-2281",
  "Vacuum Cleaner",
  "Пылесос (Vacuum Cleaner)"
 ],
 [
  172,
  "sf-2248",
  "Cordless Vacuum Cleaner",
  "Пылесос беспроводной (Cordless Vacuum Cleaner)"
 ],
 [
  72,
  "sf-2241",
  "Corded Vacuum Cleaner",
  "Пылесос проводной (Corded Vacuum Cleaner)"
 ],
 [
  83,
  "sf-2243",
  "Corded Vacuum Cleaner",
  "Пылесос проводной (Corded Vacuum Cleaner)"
 ],
 [
  92,
  "sf-2282",
  "Corded Vacuum Cleaner",
  "Пылесос беспроводной (Cordless Vacuum Cleaner)"
 ],
 [
  76,
  "sf-2280",
  "Handheld Vacuum Cleaner",
  "Пылесос ручной (Handheld Vacuum Cleaner)"
 ],
 [
  58,
  "sf-2249#",
  "Handy Vacuum Cleaner",
  "Пылесос ручной (Handy Vacuum Cleaner)"
 ],
 [
  89,
  "sf-2266",
  "Handy Vacuum Cleaner",
  "Пылесос ручной (Handy Vacuum Cleaner)"
 ],
 [
  100,
  "sf-4003",
  "Digital Rice Cooker",
  "Рисоварка электронная (Digital Rice Cooker)"
 ],
 [
  217,
  "sf-2135",
  "Electric Samovar",
  "Самовар электрический (Electric Samovar)"
 ],
 [
  202,
  "sf-2139",
  "Electric Samovar",
  "Самовар электрический (Electric Samovar)"
 ],
 [
  126,
  "sf-4031",
  "Electric Pressure Cooker",
  "Скороварка электрическая (Electric Pressure Cooker)"
 ],
 [
  98,
  "sf-4032",
  "Electric Pressure Cooker",
  "Скороварка электрическая (Electric Pressure Cooker)"
 ],
 [
  12,
  "sf-5516",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  161,
  "sf-5530",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  67,
  "sf-5543",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  34,
  "sf-5547",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  14,
  "sf-5554",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  127,
  "sf-5557",
  "Juice Extractor",
  "Соковыжималка (Juice Extractor)"
 ],
 [
  24,
  "sf-5552",
  "Slow Juicer",
  "Соковыжималка шнековая (Slow Juicer)"
 ],
 [
  183,
  "sf-5563",
  "Slow Juicer",
  "Соковыжималка шнековая (Slow Juicer)"
 ],
 [
  51,
  "sf-9515",
  "Hair Styler",
  "Стайлер для волос (Hair Styler)"
 ],
 [
  197,
  "sf-9672",
  "2in1 Hair Styler",
  "Стайлер для волос 2в1 (2in1 Hair Styler)"
 ],
 [
  162,
  "sf-4016",
  "Food Dehydrator",
  "Сушилка для овощей и фруктов (Food Dehydrator)"
 ],
 [
  153,
  "sf-4017",
  "Food Dehydrator",
  "Сушилка для овощей и фруктов (Food Dehydrator)"
 ],
 [
  44,
  "sf-6055",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  154,
  "sf-6078",
  "Sandwich maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  123,
  "sf-6148",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  234,
  "sf-6173",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  156,
  "sf-6186",
  "Sandwich maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  235,
  "sf-6188",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  49,
  "sf-6192",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  3,
  "sf-6199",
  "Sandwich Maker",
  "Сэндвичница (Sandwich Maker)"
 ],
 [
  43,
  "sf-6166",
  "Sandwich Maker 3in1",
  "Сэндвичница 3в1 (Sandwich Maker 3in1)"
 ],
 [
  52,
  "sf-6143",
  "Sandwich Maker 5in1",
  "Сэндвичница 5в1 (Sandwich Maker 5in1)"
 ],
 [
  19,
  "sf-6164",
  "Sandwich Maker Grill plate",
  "Сэндвичница-гриль (Sandwich Maker Grill Plate)"
 ],
 [
  47,
  "sf-6165",
  "Sandwich Maker Grill plate",
  "Сэндвичница-гриль (Sandwich Maker Grill Plate)"
 ],
 [
  80,
  "sf-6194",
  "Sandwich Maker Grill plate",
  "Сэндвичница-гриль (Sandwich Maker Grill Plate)"
 ],
 [
  170,
  "km-6331T",
  "Fanli Isitici",
  "Тепловентилятор (Fanlı Isıtıcı)"
 ],
 [
  27,
  "sf-6007",
  "Toaster",
  "Тостер (Toaster)"
 ],
 [
  94,
  "sf-9744",
  "Trimmer set",
  "Триммер, набор (Trimmer Set)"
 ],
 [
  104,
  "sf-9041",
  "Electric Dry Iron",
  "Утюг без пара (Electric Dry Iron)"
 ],
 [
  184,
  "sf-9042",
  "Electric Dry Iron",
  "Утюг без пара (Electric Dry Iron)"
 ],
 [
  250,
  "sf-9176A",
  "Portrable Electric Iron",
  "Утюг дорожный (Portable Electric Iron)"
 ],
 [
  249,
  "sf-9054E",
  "Travel Steam Iron",
  "Утюг дорожный паровой (Travel Steam Iron)"
 ],
 [
  31,
  "sf-9016",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  207,
  "sf-9016B",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  114,
  "sf-9034",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  245,
  "sf-9044",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  134,
  "sf-9064",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  121,
  "sf-9066S",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  133,
  "sf-9088",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  246,
  "sf-9094",
  "Electric Steamer Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  247,
  "sf-9109",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  248,
  "sf-9110",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  208,
  "sf-9113A",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  209,
  "sf-9113B",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  193,
  "sf-9119A",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  185,
  "sf-9119B",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  186,
  "sf-9129",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  210,
  "sf-9142A",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  211,
  "sf-9142B",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  212,
  "sf-9153A",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  213,
  "sf-9153B",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  214,
  "sf-9153C",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  108,
  "sf-9165",
  "Electric Steam Iron",
  "Утюг паровой (Electric Steam Iron)"
 ],
 [
  101,
  "sf-9138",
  "Industrial Gravity Steam Iron",
  "Утюг промышленный с бачком (Industrial Gravity Steam Iron)"
 ],
 [
  135,
  "sf-9139",
  "Industrial Gravity Steam Iron",
  "Утюг промышленный с бачком (Industrial Gravity Steam Iron)"
 ],
 [
  8,
  "sf-9534",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  95,
  "sf-9535",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  260,
  "sf-9580",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  196,
  "sf-9635",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  179,
  "sf-9668",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  26,
  "sf-9684A",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  39,
  "sf-9685",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  261,
  "sf-9690",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  148,
  "sf-9691",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  163,
  "sf-9692",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  113,
  "sf-9694A",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  216,
  "sf-9694A/B",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  263,
  "sf-9706",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  181,
  "sf-9725",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  132,
  "sf-9756B",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  198,
  "sf-9757",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  195,
  "sf-9768",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  266,
  "sf-9803",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  267,
  "sf-9804",
  "Hair Dryer",
  "Фен (Hair Dryer)"
 ],
 [
  160,
  "sf-9718",
  "High Speed Hair Dryer",
  "Фен высокоскоростной (High Speed Hair Dryer)"
 ],
 [
  264,
  "sf-9739",
  "High Speed Hair Dryer",
  "Фен высокоскоростной (High Speed Hair Dryer)"
 ],
 [
  265,
  "sf-9740",
  "High Speed Hair Dryer",
  "Фен высокоскоростной (High Speed Hair Dryer)"
 ],
 [
  102,
  "sf-9766",
  "High Speed Hair Dryer",
  "Фен высокоскоростной (High Speed Hair Dryer)"
 ],
 [
  262,
  "sf-9704",
  "Mounted Hair Dryer",
  "Фен настенный (Wall-Mounted Hair Dryer)"
 ],
 [
  270,
  "sf-9746",
  "5 In 1 Hot Air Styler Set",
  "Фен-стайлер 5в1, набор (5in1 Hot Air Styler Set)"
 ],
 [
  269,
  "sf-9628",
  "6 In 1 Hot Air Styler Set",
  "Фен-стайлер 6в1, набор (6in1 Hot Air Styler Set)"
 ],
 [
  55,
  "sf-9659",
  "Hot Air Styler",
  "Фен-щётка (Hot Air Styler)"
 ],
 [
  268,
  "sf-9671",
  "Hot Hair Styler",
  "Фен-щётка (Hot Hair Styler)"
 ],
 [
  165,
  "2142",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  203,
  "sf-2024",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  143,
  "sf-2025A",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  53,
  "sf-2025B",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  204,
  "sf-2035",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  164,
  "sf-2048",
  "Elecrtic Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  205,
  "sf-2058",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  222,
  "sf-2064",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  206,
  "sf-2072",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  192,
  "sf-2079",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  223,
  "sf-2087",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  64,
  "sf-2091",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  218,
  "sf-2111",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  36,
  "sf-2115",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  131,
  "sf-2116",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  70,
  "sf-2118",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  224,
  "sf-2136",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  111,
  "sf-2140",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  145,
  "sf-2150",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  107,
  "sf-2152",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  155,
  "sf-2156",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  219,
  "sf-2158",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  220,
  "sf-2175",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  221,
  "sf-2176",
  "Electric Kettle",
  "Чайник электрический (Electric Kettle)"
 ],
 [
  66,
  "sf-2120",
  "Electric Kettle Set",
  "Чайник электрический, набор (Electric Kettle Set)"
 ],
 [
  71,
  "sf-6012",
  "Electric Grill",
  "Электрогриль (Electric Grill)"
 ],
 [
  87,
  "sf-6052",
  "Electric Grill",
  "Электрогриль (Electric Grill)"
 ],
 [
  69,
  "sf-6152",
  "Electric Grill",
  "Электрогриль (Electric Grill)"
 ],
 [
  233,
  "sf-6160S",
  "Electric Grill",
  "Электрогриль (Electric Grill)"
 ],
 [
  85,
  "sf-3039",
  "Electric Hot Plate",
  "Электроплитка (Electric Hot Plate)"
 ],
 [
  48,
  "sf-3076",
  "Electric Hot Plate",
  "Электроплитка (Electric Hot Plate)"
 ],
 [
  25,
  "sf-3060",
  "Ceramic Hot Plate",
  "Электроплитка керамическая (Ceramic Hot Plate)"
 ],
 [
  225,
  "sf-3065",
  "Electric Ceramic Cooktop",
  "Электроплитка керамическая (Electric Ceramic Cooktop)"
 ],
 [
  177,
  "sf-9551",
  "3in1 Epilator",
  "Эпилятор 3в1 (3in1 Epilator)"
 ],
 [
  159,
  "sf-9742",
  "2in1 Epilator & Shaver",
  "Эпилятор и бритва 2в1 (2in1 Epilator & Shaver)"
 ],
 [
  59,
  "sf-1501",
  "Egg Boiler",
  "Яйцеварка (Egg Boiler)"
 ]
]


def main() -> None:
    apply = "--apply" in sys.argv
    if not DB_PATH.exists():
        sys.exit(f"DB not found: {DB_PATH}")
    con = sqlite3.connect(str(DB_PATH))
    todo, skipped, done_already = [], [], 0
    for pid, model, old, new in RENAMES:
        row = con.execute("SELECT name, model FROM products WHERE id = ?", (pid,)).fetchone()
        if not row:
            skipped.append((pid, model, "нет такого товара"))
        elif row[0] == new:
            done_already += 1
        elif row[0] != old or row[1] != model:
            skipped.append((pid, model, f"сейчас: {row[1]} / {row[0]!r}"))
        else:
            todo.append((pid, model, old, new))
    print(f"К переименованию: {len(todo)}, уже переименовано: {done_already}, пропущено: {len(skipped)}")
    for pid, model, old, new in todo[:15]:
        print(f"  {model:12} {old}  ->  {new}")
    if len(todo) > 15:
        print(f"  ... и ещё {len(todo) - 15}")
    for s in skipped:
        print("  ПРОПУЩЕНО:", *s)
    if not apply:
        print("\nЭто пробный запуск. Для применения: python3 tools/rename_products_ru.py --apply")
        return
    if not todo:
        print("Нечего менять.")
        return
    backup = DB_PATH.with_name(f"stock_before_rename_ru_{datetime.now():%Y%m%d_%H%M%S}.db")
    dst = sqlite3.connect(str(backup))
    con.backup(dst)
    dst.close()
    print("Бэкап базы:", backup)
    with con:
        for pid, model, old, new in todo:
            con.execute("UPDATE products SET name = ? WHERE id = ? AND name = ?", (new, pid, old))
    print(f"Готово: переименовано {len(todo)} товаров.")
    con.close()


if __name__ == "__main__":
    main()
