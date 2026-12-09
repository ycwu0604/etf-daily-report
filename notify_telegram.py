"""
Telegram Notification for ETF Rotation Alerts
==============================================
Sends formatted alert messages via Telegram Bot API.

Environment variables:
    TELEGRAM_BOT_TOKEN : Bot token (from @BotFather)
    TELEGRAM_CHAT_ID   : Chat/user ID to send to

Usage:
    from notify_telegram import send_rotation_alert
    ok = send_rotation_alert(alerts)
"""

import html
import os
import requests

MOM_WINDOW = 3  # was: from rotation_strategy import MOM_WINDOW

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def _send_message(text: str) -> bool:
    """Send a message to all configured Telegram chat IDs. Returns True if all succeeded."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("  [WARN] TELEGRAM_BOT_TOKEN not set")
        return False

    # Support multiple chat IDs: TELEGRAM_CHAT_ID, TELEGRAM_CHAT_ID_2, ...
    chat_ids = []
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if chat_id:
        chat_ids.append(chat_id)
    chat_id_2 = os.environ.get("TELEGRAM_CHAT_ID_2", "")
    if chat_id_2:
        chat_ids.append(chat_id_2)

    if not chat_ids:
        print("  [WARN] No TELEGRAM_CHAT_ID set")
        return False

    all_ok = True
    for cid in chat_ids:
        try:
            r = requests.post(
                TELEGRAM_API.format(token=token),
                json={"chat_id": cid, "text": text, "parse_mode": "HTML"},
                timeout=10,
            )
            data = r.json()
            if not data.get("ok"):
                print(f"  [ERR] Telegram API (chat {cid}): {data}")
                all_ok = False
        except Exception as e:
            print(f"  [ERR] Telegram send to {cid} failed: {e}")
            all_ok = False
    return all_ok


def text_bar(equity_pct, width: int = 10) -> str:
    """Single split bar: '█' (equity) + '░' (bond), e.g. 60 -> '████████░░'."""
    p = max(0, min(100, int(equity_pct)))
    n = round(width * p / 100)
    return "█" * n + "░" * (width - n)


def format_alert(alert: dict) -> str:
    """Format a single alert into HTML message text."""
    regime_emoji = "🔴" if alert["regime"] == "bull" else "🟢"
    regime_cn = "多頭" if alert["regime"] == "bull" else "空頭"

    if alert["delta"] > 0:
        action_text = (
            f"⬆️ <b>加碼股票</b> {alert['prev_pct']}% → {alert['new_pct']}% "
            f"(+{alert['delta']}%)"
        )
        trade_text = (
            f"操作: 買入 {alert['equity_code']} {alert['delta']}% / "
            f"賣出 {alert['bond_code']} {alert['delta']}%"
        )
    else:
        action_text = (
            f"⬇️ <b>減碼股票</b> {alert['prev_pct']}% → {alert['new_pct']}% "
            f"({alert['delta']}%)"
        )
        trade_text = (
            f"操作: 賣出 {alert['equity_code']} {abs(alert['delta'])}% / "
            f"買入 {alert['bond_code']} {abs(alert['delta'])}%"
        )

    # Include run ID if available
    run_id = os.environ.get("RUN_ID", "")
    id_tag = f" | #{run_id}" if run_id else ""

    return (
        f"📊 <b>ETF 輪動訊號</b>{id_tag} | {alert['time']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 {alert['label']}\n"
        f"{regime_emoji} {regime_cn} | {MOM_WINDOW}d動能: {alert['momentum']:+.2f}%\n"
        f"{action_text}\n"
        f"   {text_bar(alert['new_pct'])}\n"
        f"   {alert['new_pct']}%股 / {100 - alert['new_pct']}%債\n"
        f"💰 {trade_text}\n"
        f"💵 {alert['equity_code']} 收: ${alert['price']:.2f}\n"
        f"📝 {html.escape(alert['reason'])}"
    )


def send_rotation_alert(alerts: list[dict]) -> bool:
    """Send rotation alerts via Telegram. Returns True if successful."""
    if not alerts:
        return True

    # Combine all alerts into one message
    parts = []
    for a in alerts:
        parts.append(format_alert(a))
    message = "\n\n".join(parts)

    return _send_message(message)
