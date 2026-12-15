# mtg-descontos

Procura descontos em **produtos selados oficiais de Magic: The Gathering** (booster box, collector,
bundle, commander, kit inicial, Secret Lair…) no **Mercado Livre** e na **Amazon Brasil**.

- Usa as **APIs oficiais** das duas lojas (sem scraping).
- Filtra o que é lixo para esse objetivo: cartas avulsas, lotes, proxies, sleeves/acessórios, usados, outros TCGs.
- Guarda **histórico de preços** em SQLite, para separar desconto real de "preço de" inflado.
- Gera tabela no terminal + relatório HTML com filtros por loja/categoria.
- Python 3.10+, sem dependências externas.

## Configuração

```bash
cp .env.example .env   # preencha as credenciais
```

| Loja | O que precisa | Onde conseguir |
|---|---|---|
| Mercado Livre | `MELI_CLIENT_ID`, `MELI_CLIENT_SECRET` | Crie um app em https://developers.mercadolivre.com.br/devcenter |
| Amazon | `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY`, `AMAZON_PARTNER_TAG` | Conta no Amazon Associados BR → Product Advertising API |

Uma loja sem credenciais é ignorada (com aviso); dá para começar só com o Mercado Livre.

## Uso

```bash
python -m mtgdeals                          # buscas padrão, desconto ≥ 10%
python -m mtgdeals --min-discount 20 --only-official
python -m mtgdeals -q "bundle edge of eternities" -q "foundations collector" --max-price 500
python -m mtgdeals --category "Booster Box" --json saida.json
python -m mtgdeals --demo fixtures          # roda offline com dados de exemplo
```

Rode periodicamente (ex.: `cron` a cada 6h) para o histórico ficar útil:

```cron
0 */6 * * * cd /caminho/mtg-descontos && python3 -m mtgdeals --html /var/www/mtg.html >> log.txt 2>&1
```

## Como o desconto é calculado

- **Desc. anunciado**: `original_price` (ML) / `SavingBasis` (Amazon) contra o preço atual.
- **vs. histórico**: preço atual contra a mediana dos últimos 60 dias registrada pelo app.
- A lista é ordenada pelo maior dos dois. "menor preço visto" marca o mínimo histórico.

## Testes

```bash
python -m unittest discover -s tests -t .
```

## Estrutura

```
mtgdeals/
  filters.py       # regras de "é MTG selado oficial?" + categoria  ← ajuste aqui
  mercadolivre.py  # API MLB (OAuth client_credentials)
  amazon.py        # PA-API 5.0 com assinatura SigV4
  store.py         # histórico SQLite
  report.py        # tabela + HTML
  cli.py           # linha de comando
```
