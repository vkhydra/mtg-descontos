"""Classifica anúncios: é um produto selado oficial de MTG? De que tipo?

Marketplaces são cheios de cartas avulsas, proxies, lotes e acessórios genéricos.
Aqui ficam as regras para separar só o produto lacrado oficial.
"""
from __future__ import annotations

import re
import unicodedata

# Ordem importa: o primeiro padrão que casar define a categoria.
CATEGORIES: list[tuple[str, list[str]]] = [
    ("Collector Booster Box", [r"collector.*(box|caixa|display)", r"(box|caixa|display).*collector"]),
    ("Booster Box",           [r"booster box", r"(caixa|display|box) (de |com )?(\d+ )?(play |draft |set )?boosters?",
                               r"(play|draft|set) boosters? (box|display|caixa)", r"\b(30|36) (play |draft |set )?boosters?"]),
    ("Collector Booster",     [r"collector booster"]),
    ("Bundle",                [r"\bbundle\b", r"fat pack"]),
    ("Commander Deck",        [r"commander", r"deck de comandante", r"precon"]),
    ("Secret Lair",           [r"secret lair"]),
    ("Starter / Kit",         [r"starter kit", r"kit inicial", r"kit (de )?inicio", r"jumpstart", r"starter deck",
                               r"deck (inicial|pronto)", r"challenger deck", r"(kit|pack) (de )?pre[- ]?(release|lancamento)"]),
    ("Booster",               [r"\bboosters?\b", r"\bpacote\b", r"\bpack\b"]),
]

BRAND_PATTERNS = [r"\bmagic\b", r"\bmtg\b", r"magic:? the gathering", r"wizards of the coast"]

# Se aparecer qualquer um destes, descarta.
EXCLUDE_PATTERNS = [
    r"carta(s)? avulsa", r"\bavulsa\b", r"\bproxy\b", r"\bproxies\b", r"\breplica\b", r"\bfake\b", r"\bcustom\b",
    r"\bsleeves?\b", r"\bshields?\b", r"\bprotetor", r"\bplaymat\b", r"\btapete\b", r"\bdeck ?box\b",
    r"\bdados?\b", r"\bfichario\b", r"\bbinder\b", r"\bpasta\b",
    r"\blote\b", r"\bkg\b", r"\bunidades? de cartas\b", r"\b\d+ cartas (aleatorias|comuns|incomuns)",
    r"\busad[oa]s?\b", r"\baberto\b", r"\bsem lacre\b", r"\bjogad[oa]\b", r"\bfoil avulsa\b",
    r"pokemon", r"yu-?gi-?oh", r"one piece", r"lorcana", r"digimon", r"flesh and blood", r"star wars unlimited",
    r"\bcamiseta\b", r"\bcaneca\b", r"\bchaveiro\b", r"\bpelucia\b", r"\bfunko\b", r"\blivro\b", r"\bposter\b",
]

_EXCLUDE_RE = re.compile("|".join(EXCLUDE_PATTERNS))
_BRAND_RE = re.compile("|".join(BRAND_PATTERNS))
_CATEGORY_RES = [(name, re.compile("|".join(pats))) for name, pats in CATEGORIES]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text.lower()).strip()


def classify(title: str, brand: str | None = None) -> str | None:
    """Retorna a categoria do produto, ou None se não for MTG selado oficial."""
    t = normalize(title)
    b = normalize(brand or "")
    if _EXCLUDE_RE.search(t):
        return None
    if not (_BRAND_RE.search(t) or _BRAND_RE.search(b)):
        return None
    for name, rx in _CATEGORY_RES:
        if rx.search(t):
            return name
    return None
