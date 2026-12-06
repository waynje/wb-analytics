from pathlib import Path
import sqlite3

REPORT_SQL = """
WITH articles AS (
    SELECT supplier_article FROM orders
    UNION SELECT supplier_article FROM sales
    UNION SELECT supplier_article FROM stocks
),
order_stats AS (
    SELECT
        supplier_article,
        COUNT(DISTINCT CASE WHEN is_cancel = 0 THEN srid END) AS orders_count,
        COUNT(DISTINCT CASE WHEN is_cancel = 1 THEN srid END) AS cancellations
    FROM orders
    GROUP BY supplier_article
),
sale_stats AS (
    SELECT
        supplier_article,
        COUNT(DISTINCT CASE WHEN sale_id LIKE 'S%' THEN sale_id END) AS purchases,
        COUNT(DISTINCT CASE WHEN sale_id LIKE 'R%' THEN sale_id END) AS returns,
        SUM(for_pay) AS for_pay
    FROM (
        SELECT * FROM sales
    )
    GROUP BY supplier_article
)
SELECT
    a.supplier_article AS article,
    COALESCE(o.orders_count, 0) AS orders_count,
    COALESCE(o.cancellations, 0) AS cancellations,
    COALESCE(s.purchases, 0) AS purchases,
    COALESCE(s.returns, 0) AS returns,
    CASE
        WHEN COALESCE(s.purchases, 0) + COALESCE(s.returns, 0) = 0 THEN 0
        ELSE ROUND(
            100.0 * s.purchases / (s.purchases + s.returns), 1
        )
    END AS buyout_percent,
    ROUND(COALESCE(s.for_pay, 0), 2) AS for_pay
FROM articles a
LEFT JOIN order_stats o ON o.supplier_article = a.supplier_article
LEFT JOIN sale_stats s ON s.supplier_article = a.supplier_article
ORDER BY a.supplier_article;
"""

STOCK_SQL = """
WITH order_stats AS (
    SELECT supplier_article, COUNT(DISTINCT srid) AS orders_count
    FROM orders
    WHERE is_cancel = 0
    GROUP BY supplier_article
),
stock_stats AS (
    SELECT supplier_article, SUM(quantity) AS stock_quantity
    FROM stocks
    GROUP BY supplier_article
)
SELECT
    a.supplier_article AS article,
    COALESCE(st.stock_quantity, 0) AS stock_quantity,
    COALESCE(o.orders_count, 0) AS weekly_orders,
    ROUND(COALESCE(o.orders_count, 0) / 7.0, 2) AS average_daily_orders,
    CASE
        WHEN COALESCE(o.orders_count, 0) = 0 THEN NULL
        ELSE ROUND(COALESCE(st.stock_quantity, 0) * 7.0 / o.orders_count, 1)
    END AS stock_days
FROM (
    SELECT supplier_article FROM orders
    UNION SELECT supplier_article FROM stocks
) a
LEFT JOIN stock_stats st ON st.supplier_article = a.supplier_article
LEFT JOIN order_stats o ON o.supplier_article = a.supplier_article
ORDER BY stock_days;
"""


def get_report(conn):
    return [dict(row) for row in conn.execute(REPORT_SQL).fetchall()]


def get_stock_risks(conn, threshold_days=14):
    rows = [dict(row) for row in conn.execute(STOCK_SQL).fetchall()]
    return [
        row for row in rows
        if row["stock_days"] is not None and row["stock_days"] < threshold_days
    ]


def add_total_row(rows):
    total = {
        "article": "ИТОГО",
        "orders_count": sum(r["orders_count"] for r in rows),
        "cancellations": sum(r["cancellations"] for r in rows),
        "purchases": sum(r["purchases"] for r in rows),
        "returns": sum(r["returns"] for r in rows),
        "buyout_percent": 0,
        "for_pay": round(sum(r["for_pay"] for r in rows), 2),
    }
    denominator = total["purchases"] + total["returns"]
    if denominator:
        total["buyout_percent"] = round(total["purchases"] / denominator * 100, 1)
    return rows + [total]
