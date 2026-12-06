import csv
import os
from pathlib import Path

HEADERS = [
    ("article", "Артикул"),
    ("orders_count", "Заказы, шт."),
    ("cancellations", "Отмены, шт."),
    ("purchases", "Выкупы, шт."),
    ("returns", "Возвраты, шт."),
    ("buyout_percent", "Процент выкупа"),
    ("for_pay", "К перечислению, руб."),
]


def write_csv(rows, path="report.csv"):
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow([label for _, label in HEADERS])
        for row in rows:
            writer.writerow([row[key] for key, _ in HEADERS])
    return path


def write_google_sheet(rows):
    sheet_id = os.getenv("GOOGLE_SHEET_ID")
    credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
    if not sheet_id:
        return False

    import gspread
    from google.oauth2.service_account import Credentials

    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    credentials = Credentials.from_service_account_file(credentials_file, scopes=scopes)
    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(sheet_id)
    try:
        worksheet = spreadsheet.worksheet("Отчёт")
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title="Отчёт", rows=30, cols=10)

    values = [[label for _, label in HEADERS]]
    values += [[row[key] for key, _ in HEADERS] for row in rows]
    worksheet.clear()
    worksheet.update(values, "A1")
    return True
