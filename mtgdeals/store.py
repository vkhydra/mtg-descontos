"""Histórico de preços em SQLite: é o que permite distinguir desconto real de 'preço de' inflado."""
from __future__ import annotations

import sqlite3
import statistics
from datetime import datetime, timedelta, timezone

from .models import Offer

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    source TEXT NOT NULL,
    item_id TEXT NOT NULL,
    title TEXT,
    price REAL NOT NULL,
    original_price REAL,
    seen_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_prices_item ON prices(source, item_id, seen_at);
CREATE TABLE IF NOT EXISTS notified (
    source TEXT NOT NULL,
    item_id TEXT NOT NULL,
    price REAL NOT NULL,
    notified_at TEXT NOT NULL,
    PRIMARY KEY (source, item_id)
);
"""

# Só avisa de novo sobre o mesmo anúncio se o preço cair pelo menos isto.
RENOTIFY_DROP = 0.03


class PriceStore:
    def __init__(self, path: str = "precos.db"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def enrich(self, offers: list[Offer], days: int = 60) -> None:
        """Preenche mediana/mínimo históricos (antes de gravar a observação atual)."""
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        for o in offers:
            rows = [r[0] for r in self.db.execute(
                "SELECT price FROM prices WHERE source=? AND item_id=? AND seen_at>=?",
                (o.source, o.item_id, since))]
            if rows:
                o.history_median = statistics.median(rows)
                o.history_min = min(rows)

    def record(self, offers: list[Offer]) -> None:
        self.db.executemany(
            "INSERT INTO prices VALUES (?,?,?,?,?,?)",
            [(o.source, o.item_id, o.title, o.price, o.original_price, o.seen_at) for o in offers])
        self.db.commit()

    def should_notify(self, o: Offer) -> bool:
        row = self.db.execute("SELECT price FROM notified WHERE source=? AND item_id=?",
                              (o.source, o.item_id)).fetchone()
        return row is None or o.price <= row[0] * (1 - RENOTIFY_DROP)

    def mark_notified(self, o: Offer) -> None:
        self.db.execute("INSERT OR REPLACE INTO notified VALUES (?,?,?,?)",
                        (o.source, o.item_id, o.price, o.seen_at))
        self.db.commit()
