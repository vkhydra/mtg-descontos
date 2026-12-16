"""Envia alertas para você mesmo por um bot do Telegram (API oficial, grátis)."""
from __future__ import annotations

import html
import json
import os
import time

from .http import request_json
from .models import Offer
from .report import SOURCE_LABEL, brl


class Telegram:
    def __init__(self, token: str | None = None, chat_id: str | None = None):
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    @property
    def configured(self) -> bool:
        return bool(self.token and self.chat_id)

    def send(self, text: str) -> None:
        payload = json.dumps({"chat_id": self.chat_id, "text": text, "parse_mode": "HTML",
                              "link_preview_options": {"is_disabled": False}}).encode()
        request_json(f"https://api.telegram.org/bot{self.token}/sendMessage", method="POST",
                     data=payload, headers={"Content-Type": "application/json"})
        time.sleep(0.5)  # respeita o limite de mensagens por segundo


def format_offer(o: Offer) -> str:
    e = html.escape
    head = f"🔥 <b>-{o.best_discount:.0f}%</b>" if o.best_discount >= 1 else "🎯"
    lines = [f"{head} {e(o.title)}"]
    price = f"<b>{brl(o.price)}</b>"
    if o.original_price and o.original_price > o.price:
        price += f" <s>{brl(o.original_price)}</s>"
    extra = [SOURCE_LABEL[o.source]]
    if o.official_store:
        extra.append("loja oficial" if o.source == "mercadolivre" else "vendido pela Amazon")
    lines.append(f"{price} · {' · '.join(extra)}")
    if o.wish:
        lines.append(f"🎯 lista de desejos: abaixo de {brl(o.wish_max)}")
    if o.is_all_time_low and o.history_median:
        lines.append(f"📉 menor preço já visto (mediana {brl(o.history_median)})")
    lines.append(e(o.url))
    return "\n".join(lines)
