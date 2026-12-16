"""Lista de desejos: produtos específicos com o preço máximo que você pagaria.

Arquivo `desejos.toml` na raiz do projeto:

    [[desejo]]
    busca = "edge of eternities bundle"   # termo pesquisado nas lojas
    contem = ["edge of eternities", "bundle"]  # (opcional) palavras que o título precisa ter
    preco_max = 280
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .filters import normalize
from .models import Offer


@dataclass
class Wish:
    busca: str
    preco_max: float
    contem: list[str] = field(default_factory=list)

    @property
    def words(self) -> list[str]:
        return [normalize(w) for w in (self.contem or [self.busca])]

    def matches(self, o: Offer) -> bool:
        title = normalize(o.title)
        return o.price <= self.preco_max and all(w in title for w in self.words)


def load(path: str = "desejos.toml") -> list[Wish]:
    p = Path(path)
    if not p.exists():
        return []
    data = tomllib.loads(p.read_text(encoding="utf-8"))
    return [Wish(busca=d["busca"], preco_max=float(d["preco_max"]), contem=d.get("contem", []))
            for d in data.get("desejo", [])]


def apply(wishes: list[Wish], offers: list[Offer]) -> None:
    for o in offers:
        for w in wishes:
            if w.matches(o):
                o.wish, o.wish_max = w.busca, w.preco_max
                break
