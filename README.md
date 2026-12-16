# mtg-descontos

Alerta pessoal de descontos em **produtos selados oficiais de Magic: The Gathering**
(booster box, collector, bundle, commander, kit inicial, Secret Lair…) no **Mercado Livre**
e na **Amazon Brasil**, direto no seu **Telegram**.

- Roda sozinho no GitHub Actions a cada 6 horas (repositório privado, sem site público).
- Usa as APIs oficiais das lojas (sem scraping).
- Descarta carta avulsa, lote, proxy, sleeve/acessório, usado e outros TCGs.
- Guarda histórico de preços (`data/precos.db`) para separar desconto real de "preço de" inflado.
- **Lista de desejos** (`desejos.toml`): avisa quando um produto específico ficar abaixo do seu preço.
- Não repete alerta do mesmo anúncio, a menos que o preço caia mais 3%.

## Configuração (uma vez só)

### 1. Mercado Livre
1. Entre em https://developers.mercadolivre.com.br/devcenter e clique em **Criar aplicação**.
2. Preencha nome/descrição; em "URI de redirect" pode usar `https://github.com`.
3. Copie o **App ID** (Client ID) e a **Chave secreta** (Client Secret).

### 2. Bot do Telegram
1. No Telegram, abra o **@BotFather**, mande `/newbot` e siga as instruções. Ele te dá um **token**.
2. Abra uma conversa com o seu bot novo e mande qualquer mensagem (ex.: "oi").
3. No navegador, abra `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates`
   e procure `"chat":{"id":123456789` — esse número é o seu **chat id**.

### 3. Cadastrar os segredos no GitHub
No repositório: **Settings → Secrets and variables → Actions → New repository secret**:

| Nome | Valor |
|---|---|
| `MELI_CLIENT_ID` | App ID do Mercado Livre |
| `MELI_CLIENT_SECRET` | Chave secreta do Mercado Livre |
| `TELEGRAM_BOT_TOKEN` | token do BotFather |
| `TELEGRAM_CHAT_ID` | seu chat id |
| `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY`, `AMAZON_PARTNER_TAG` | opcional (exige conta Amazon Associados com vendas) |

### 4. Testar
**Actions → Buscar descontos MTG → Run workflow.** Em ~1 minuto chegam os alertas no Telegram.
O relatório HTML completo de cada execução fica em "Artifacts", na página da execução.

## Ajustes

- **Lista de desejos:** edite `desejos.toml` (dá para editar direto no site do GitHub).
- **Desconto mínimo, buscas, frequência:** em `.github/workflows/buscar.yml`, mude o `cron` ou
  acrescente opções ao comando, ex.: `--min-discount 20 --only-official --max-price 600`.
- **O que conta como produto válido:** `mtgdeals/filters.py`.

## Rodar no seu computador (opcional)

```bash
cp .env.example .env            # preencha as chaves
python3 -m mtgdeals             # tabela no terminal + descontos.html
python3 -m mtgdeals --notify    # também manda os alertas no Telegram
python3 -m mtgdeals --demo fixtures   # dados de exemplo, sem chaves
python3 -m unittest discover -s tests -t .   # testes
```

Requer Python 3.11+, sem dependências externas.
