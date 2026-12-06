from pathlib import Path
from dotenv import load_dotenv

from database import connect, init_db, load_data
from analytics import get_report, get_stock_risks, add_total_row
from exports import write_csv, write_google_sheet
from notifications import send_telegram


def main():
    load_dotenv()
    conn = connect()
    try:
        init_db(conn)
        load_data(conn)
        report = add_total_row(get_report(conn))
        risks = get_stock_risks(conn)

        csv_path = write_csv(report)
        print(f"CSV отчёт обновлён: {csv_path.resolve()}")

        try:
            if write_google_sheet(report):
                print("Google Таблица обновлена (лист «Отчёт»).")
        except Exception as error:
            print(f"Google Sheets недоступен, CSV сохранён. Причина: {error}")

        try:
            send_telegram(risks)
        except Exception as error:
            print(f"Telegram не отправлен: {error}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
