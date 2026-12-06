import sqlite3
from src.analytics import get_report, get_stock_risks, add_total_row
from src.database import init_db


def sample_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            ("o1", "2026-11-23", "A", "W", "R", 100, 0, 100, 0),
            ("o2", "2026-11-24", "A", "W", "R", 100, 0, 100, 1),
        ],
    )
    conn.executemany(
        "INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("S1", "o1", "2026-11-24", "A", "W", 100, 75),
            ("R1", "o1", "2026-11-25", "A", "W", -100, -75),
        ],
    )
    conn.execute("INSERT INTO stocks VALUES ('A', 'W', 1)")
    return conn


def test_report_counts_unique_operations_and_net_for_pay():
    conn = sample_db()
    row = get_report(conn)[0]
    assert row["orders_count"] == 1
    assert row["cancellations"] == 1
    assert row["purchases"] == 1
    assert row["returns"] == 1
    assert row["buyout_percent"] == 50.0
    assert row["for_pay"] == 0.0


def test_stock_risk_and_total_row():
    conn = sample_db()
    assert get_stock_risks(conn)[0]["stock_days"] == 7.0
    rows = add_total_row(get_report(conn))
    assert rows[-1]["article"] == "ИТОГО"
    assert rows[-1]["for_pay"] == 0.0
