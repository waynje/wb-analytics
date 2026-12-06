import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "analytics.db"
DATA_DIR = ROOT / "data"


def connect(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    conn.executescript("""
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS orders (
        srid TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        supplier_article TEXT NOT NULL,
        warehouse_name TEXT NOT NULL,
        region_name TEXT,
        total_price REAL NOT NULL,
        discount_percent REAL NOT NULL,
        price_with_disc REAL NOT NULL,
        is_cancel INTEGER NOT NULL CHECK (is_cancel IN (0, 1))
    );

    CREATE TABLE IF NOT EXISTS sales (
        sale_id TEXT PRIMARY KEY,
        srid TEXT NOT NULL,
        date TEXT NOT NULL,
        supplier_article TEXT NOT NULL,
        warehouse_name TEXT NOT NULL,
        price_with_disc REAL NOT NULL,
        for_pay REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS stocks (
        supplier_article TEXT NOT NULL,
        warehouse_name TEXT NOT NULL,
        quantity INTEGER NOT NULL CHECK (quantity >= 0),
        PRIMARY KEY (supplier_article, warehouse_name)
    );
    """)
    conn.commit()


def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def deduplicate(rows, key_fields):
    if isinstance(key_fields, str):
        key_fields = (key_fields,)
    unique = {}
    for row in rows:
        key = tuple(row[field] for field in key_fields)
        if key in unique and unique[key] != row:
            raise ValueError(f"Conflicting duplicate record for key={key}")
        unique[key] = row
    return list(unique.values())


def load_data(conn, data_dir=DATA_DIR):
    orders = load_json(Path(data_dir) / "orders.json")
    sales = load_json(Path(data_dir) / "sales.json")
    stocks = load_json(Path(data_dir) / "stocks.json")

    orders = deduplicate(orders, "srid")
    sales = deduplicate(sales, "saleID")
    stocks = deduplicate(stocks, ("supplierArticle", "warehouseName"))

    with conn:
        conn.execute("DELETE FROM orders")
        conn.execute("DELETE FROM sales")
        conn.execute("DELETE FROM stocks")

        conn.executemany("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (r["srid"], r["date"], r["supplierArticle"], r["warehouseName"],
             r.get("regionName"), r["totalPrice"], r["discountPercent"],
             r["priceWithDisc"], int(bool(r["isCancel"])))
            for r in orders
        ])

        conn.executemany("""
            INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (r["saleID"], r["srid"], r["date"], r["supplierArticle"],
             r["warehouseName"], r["priceWithDisc"], r["forPay"])
            for r in sales
        ])

        conn.executemany("""
            INSERT INTO stocks VALUES (?, ?, ?)
        """, [
            (r["supplierArticle"], r["warehouseName"], r["quantity"])
            for r in stocks
        ])
