import os
import requests


def send_telegram(risks):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT_ID не заданы.")
        return False

    if not risks:
        message = "WB: артикулов с запасом меньше 14 дней нет."
    else:
        lines = ["WB: товары в зоне риска (запас меньше 14 дней):"]
        for item in risks:
            lines.append(
                f"{item['article']} - остаток {item['stock_quantity']} шт.; "
                f"запас {item['stock_days']:.1f} дн."
            )
        message = "\n".join(lines)

    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message},
        timeout=15,
    )
    response.raise_for_status()
    return True
