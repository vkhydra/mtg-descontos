from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


@dataclass
class Offer:
    """Uma oferta normalizada, independente da loja de origem."""

    source: str                 # "mercadolivre" | "amazon"
    item_id: str                # MLB... ou ASIN
    title: str
    price: float                # preço atual (BRL)
    url: str
    original_price: float | None = None   # preço "de" informado pela loja
    seller: str | None = None
    official_store: bool = False          # loja oficial (ML) / vendido pela Amazon
    image: str | None = None
    category: str | None = None           # preenchido pelo classificador
    seen_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    # preenchidos após comparar com o histórico
    history_median: float | None = None
    history_min: float | None = None
    # preenchido quando o anúncio casa com um item da lista de desejos
    wish: str | None = None
    wish_max: float | None = None

    @property
    def listed_discount(self) -> float:
        """Desconto anunciado pela loja (preço 'de' x 'por'), em %."""
        if self.original_price and self.original_price > self.price:
            return round((1 - self.price / self.original_price) * 100, 1)
        return 0.0

    @property
    def history_discount(self) -> float:
        """Desconto em relação à mediana de preço observada por nós, em %."""
        if self.history_median and self.history_median > self.price:
            return round((1 - self.price / self.history_median) * 100, 1)
        return 0.0

    @property
    def is_all_time_low(self) -> bool:
        return self.history_min is not None and self.price <= self.history_min

    @property
    def best_discount(self) -> float:
        return max(self.listed_discount, self.history_discount)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(
            listed_discount=self.listed_discount,
            history_discount=self.history_discount,
            best_discount=self.best_discount,
            is_all_time_low=self.is_all_time_low,
        )
        return d
