from __future__ import annotations

import html

from .models import Offer

SOURCE_LABEL = {"mercadolivre": "Mercado Livre", "amazon": "Amazon"}


def brl(v: float | None) -> str:
    if v is None:
        return "-"
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def print_table(offers: list[Offer]) -> None:
    if not offers:
        print("Nenhuma oferta encontrada com os filtros atuais.")
        return
    print(f"{'Desc.':>6}  {'Preço':>12}  {'De':>12}  {'Loja':<13} {'Categoria':<22} Título")
    print("-" * 120)
    for o in offers:
        flags = (" ★oficial" if o.official_store else "") + (" ↓mínimo" if o.is_all_time_low and o.history_median else "")
        print(f"{o.best_discount:>5.0f}%  {brl(o.price):>12}  {brl(o.original_price):>12}  "
              f"{SOURCE_LABEL[o.source]:<13} {o.category or '':<22} {o.title[:60]}{flags}")
        print(f"{'':>8}{o.url}")


def write_html(offers: list[Offer], path: str) -> None:
    rows = []
    for o in offers:
        e = html.escape
        badges = []
        if o.official_store:
            badges.append('<span class="b ok">loja oficial</span>' if o.source == "mercadolivre"
                          else '<span class="b ok">vendido pela Amazon</span>')
        if o.is_all_time_low and o.history_median:
            badges.append('<span class="b low">menor preço visto</span>')
        img = f'<img src="{e(o.image)}" alt="" loading="lazy">' if o.image else ""
        rows.append(f"""<tr data-src="{o.source}" data-cat="{e(o.category or '')}">
<td>{img}</td>
<td><a href="{e(o.url)}" target="_blank" rel="noopener">{e(o.title)}</a><div>{''.join(badges)}</div></td>
<td>{e(o.category or '')}</td><td>{SOURCE_LABEL[o.source]}<br><small>{e(o.seller or '')}</small></td>
<td class="n"><b>{brl(o.price)}</b><br><small><s>{brl(o.original_price) if o.original_price else ''}</s></small></td>
<td class="n">{o.listed_discount:.0f}%</td>
<td class="n">{f'{o.history_discount:.0f}%' if o.history_median else '-'}<br><small>{('mediana ' + brl(o.history_median)) if o.history_median else ''}</small></td>
</tr>""")
    cats = sorted({o.category for o in offers if o.category})
    cat_opts = "".join(f"<option>{html.escape(c)}</option>" for c in cats)
    doc = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Descontos MTG</title>
<style>
body{{font:14px/1.4 system-ui,sans-serif;margin:24px;color:#1d1d1f;background:#fafafa}}
h1{{font-size:20px;margin:0 0 4px}} .sub{{color:#666;margin-bottom:16px}}
.f{{display:flex;gap:8px;margin-bottom:12px}} select,input{{padding:6px;border:1px solid #ccc;border-radius:6px}}
table{{border-collapse:collapse;width:100%;background:#fff}} th,td{{padding:8px;border-bottom:1px solid #eee;vertical-align:middle;text-align:left}}
th{{font-size:12px;color:#666;font-weight:600}} td.n,th.n{{text-align:right;white-space:nowrap}}
img{{width:56px;height:56px;object-fit:contain}} a{{color:#0a58ca;text-decoration:none}} small{{color:#777}}
.b{{display:inline-block;font-size:11px;padding:1px 6px;border-radius:9px;margin:4px 4px 0 0}}
.ok{{background:#e6f4ea;color:#1e6b35}} .low{{background:#fde8e8;color:#a1271b}}
</style></head><body>
<h1>Descontos em produtos oficiais de Magic: The Gathering</h1>
<div class="sub">{len(offers)} ofertas, ordenadas pelo maior desconto. "Desc. anunciado" usa o preço "de" da loja; "vs. histórico" compara com a mediana dos preços que este app já registrou.</div>
<div class="f"><select id="src"><option value="">Todas as lojas</option><option value="mercadolivre">Mercado Livre</option><option value="amazon">Amazon</option></select>
<select id="cat"><option value="">Todas as categorias</option>{cat_opts}</select>
<input id="q" placeholder="Filtrar por texto (ex.: Foundations)"></div>
<table><thead><tr><th></th><th>Produto</th><th>Categoria</th><th>Loja</th><th class="n">Preço</th><th class="n">Desc. anunciado</th><th class="n">vs. histórico</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<script>
const f=()=>{{const s=src.value,c=cat.value,t=q.value.toLowerCase();
document.querySelectorAll('tbody tr').forEach(r=>{{r.hidden=(s&&r.dataset.src!==s)||(c&&r.dataset.cat!==c)||(t&&!r.textContent.toLowerCase().includes(t))}})}};
[src,cat,q].forEach(e=>e.addEventListener('input',f));
</script></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
