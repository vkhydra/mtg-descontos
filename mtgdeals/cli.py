from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .amazon import Amazon
from .filters import classify
from .mercadolivre import MercadoLivre
from .models import Offer
from .report import print_table, write_html
from .store import PriceStore
from .telegram import Telegram, format_offer
from . import watchlist

DEFAULT_QUERIES = [
    "magic the gathering booster box",
    "magic the gathering collector booster",
    "magic the gathering bundle",
    "magic the gathering commander deck",
    "magic the gathering play booster",
    "mtg secret lair",
    "magic the gathering kit inicial",
]


def load_env(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"\''))


def load_fixtures(directory: str) -> list[Offer]:
    offers: list[Offer] = []
    d = Path(directory)
    ml = d / "mercadolivre.json"
    if ml.exists():
        offers += [MercadoLivre.parse(r) for r in json.loads(ml.read_text())["results"]]
    am = d / "amazon.json"
    if am.exists():
        offers += [o for o in (Amazon.parse(i) for i in json.loads(am.read_text())["SearchResult"]["Items"]) if o]
    return offers


def collect(queries: list[str], pages: int) -> list[Offer]:
    offers: list[Offer] = []
    for provider in (MercadoLivre(), Amazon()):
        if not provider.configured:
            print(f"[aviso] {provider.name}: credenciais não configuradas, pulando (veja .env.example)", file=sys.stderr)
            continue
        for q in queries:
            try:
                found = provider.search(q, pages=pages)
                print(f"[{provider.name}] '{q}': {len(found)} anúncios", file=sys.stderr)
                offers += found
            except Exception as e:  # uma busca falhar não derruba as outras
                print(f"[erro] {provider.name} '{q}': {e}", file=sys.stderr)
    return offers


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mtgdeals", description="Procura descontos em produtos oficiais de MTG no Mercado Livre e na Amazon.")
    ap.add_argument("-q", "--query", action="append", help="termo de busca (pode repetir); padrão: lista embutida")
    ap.add_argument("--pages", type=int, default=2, help="páginas por busca (padrão 2)")
    ap.add_argument("--min-discount", type=float, default=10, help="desconto mínimo em %% (padrão 10)")
    ap.add_argument("--max-price", type=float, help="preço máximo em R$")
    ap.add_argument("--only-official", action="store_true", help="só lojas oficiais do ML / vendido pela Amazon")
    ap.add_argument("--category", help="filtra por categoria (ex.: 'Bundle', 'Booster Box')")
    ap.add_argument("--db", default="precos.db", help="arquivo SQLite do histórico")
    ap.add_argument("--html", default="descontos.html", help="relatório HTML de saída ('' para não gerar)")
    ap.add_argument("--json", help="também salva os resultados em JSON")
    ap.add_argument("--demo", metavar="DIR", help="usa respostas salvas em DIR em vez das APIs (ex.: fixtures)")
    ap.add_argument("--wishlist", default="desejos.toml", help="arquivo da lista de desejos")
    ap.add_argument("--notify", action="store_true", help="manda as ofertas novas para o seu Telegram")
    ap.add_argument("--max-alerts", type=int, default=15, help="máximo de alertas por execução (padrão 15)")
    args = ap.parse_args(argv)

    load_env()
    wishes = watchlist.load(args.wishlist)
    queries = list(dict.fromkeys((args.query or DEFAULT_QUERIES) + [w.busca for w in wishes]))
    raw = load_fixtures(args.demo) if args.demo else collect(queries, args.pages)

    # dedup + classificação
    seen: dict[tuple[str, str], Offer] = {}
    for o in raw:
        o.category = classify(o.title)
        if o.category and o.price > 0:
            seen.setdefault((o.source, o.item_id), o)
    offers = list(seen.values())

    store = PriceStore(args.db)
    store.enrich(offers)
    watchlist.apply(wishes, offers)
    store.record(offers)

    result = [
        o for o in offers
        if (o.best_discount >= args.min_discount or o.wish)
        and (args.max_price is None or o.price <= args.max_price)
        and (not args.only_official or o.official_store)
        and (not args.category or (o.category or "").lower() == args.category.lower())
    ]
    result.sort(key=lambda o: (o.wish is not None, o.best_discount), reverse=True)

    print(f"{len(raw)} anúncios lidos, {len(offers)} produtos MTG selados, {len(result)} com desconto ≥ {args.min_discount:.0f}%\n")
    print_table(result)
    if args.html:
        write_html(result, args.html)
        print(f"\nRelatório: {Path(args.html).resolve()}")
    if args.json:
        Path(args.json).write_text(json.dumps([o.to_dict() for o in result], ensure_ascii=False, indent=2))
    if args.notify:
        notify(store, result, args.max_alerts)
    return 0


def notify(store: PriceStore, offers: list[Offer], limit: int) -> None:
    tg = Telegram()
    if not tg.configured:
        print("[aviso] Telegram não configurado (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID), sem alertas", file=sys.stderr)
        return
    new = [o for o in offers if store.should_notify(o)][:limit]
    for o in new:
        tg.send(format_offer(o))
        store.mark_notified(o)
    print(f"{len(new)} alerta(s) enviado(s) no Telegram", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
