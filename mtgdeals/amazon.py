"""Amazon Brasil via Product Advertising API 5.0 (requer conta Amazon Associados).

Credenciais: https://associados.amazon.com.br -> Ferramentas -> Product Advertising API.
A assinatura AWS SigV4 é feita aqui mesmo, sem dependências.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timezone

from .http import request_json
from .models import Offer

HOST = "webservices.amazon.com.br"
REGION = "us-east-1"
SERVICE = "ProductAdvertisingAPI"
PATH = "/paapi5/searchitems"
TARGET = "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems"

RESOURCES = [
    "ItemInfo.Title",
    "ItemInfo.ByLineInfo",
    "Images.Primary.Medium",
    "Offers.Listings.Price",
    "Offers.Listings.SavingBasis",
    "Offers.Listings.MerchantInfo",
    "Offers.Listings.Condition",
]


def _hmac(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def sign_v4(access_key: str, secret_key: str, payload: str, now: datetime) -> dict:
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date = now.strftime("%Y%m%d")
    headers = {
        "content-encoding": "amz-1.0",
        "content-type": "application/json; charset=utf-8",
        "host": HOST,
        "x-amz-date": amz_date,
        "x-amz-target": TARGET,
    }
    signed = ";".join(sorted(headers))
    canonical = "\n".join([
        "POST", PATH, "",
        "".join(f"{k}:{headers[k]}\n" for k in sorted(headers)),
        signed,
        hashlib.sha256(payload.encode()).hexdigest(),
    ])
    scope = f"{date}/{REGION}/{SERVICE}/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
    k = _hmac(_hmac(_hmac(_hmac(("AWS4" + secret_key).encode(), date), REGION), SERVICE), "aws4_request")
    sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    headers["Authorization"] = (f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
                                f"SignedHeaders={signed}, Signature={sig}")
    return headers


class Amazon:
    name = "amazon"

    def __init__(self, access_key=None, secret_key=None, partner_tag=None):
        self.access_key = access_key or os.getenv("AMAZON_ACCESS_KEY")
        self.secret_key = secret_key or os.getenv("AMAZON_SECRET_KEY")
        self.partner_tag = partner_tag or os.getenv("AMAZON_PARTNER_TAG")
        self._last_call = 0.0

    @property
    def configured(self) -> bool:
        return bool(self.access_key and self.secret_key and self.partner_tag)

    def search(self, query: str, pages: int = 2) -> list[Offer]:
        offers: list[Offer] = []
        for page in range(1, pages + 1):
            payload = json.dumps({
                "Keywords": query,
                "PartnerTag": self.partner_tag,
                "PartnerType": "Associates",
                "Marketplace": "www.amazon.com.br",
                "Condition": "New",
                "ItemCount": 10,
                "ItemPage": page,
                "Resources": RESOURCES,
            })
            # limite padrão da PA-API: 1 requisição por segundo
            wait = 1.1 - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            headers = sign_v4(self.access_key, self.secret_key, payload, datetime.now(timezone.utc))
            data = request_json(f"https://{HOST}{PATH}", method="POST", headers=headers, data=payload.encode())
            self._last_call = time.time()
            items = (data.get("SearchResult") or {}).get("Items", [])
            offers.extend(o for o in (self.parse(i) for i in items) if o)
            if len(items) < 10:
                break
        return offers

    @staticmethod
    def parse(item: dict) -> Offer | None:
        listings = (item.get("Offers") or {}).get("Listings") or []
        if not listings:
            return None
        lst = listings[0]
        price = (lst.get("Price") or {}).get("Amount")
        if price is None:
            return None
        info = item.get("ItemInfo") or {}
        brand = (((info.get("ByLineInfo") or {}).get("Brand")) or {}).get("DisplayValue")
        merchant = (lst.get("MerchantInfo") or {}).get("Name")
        basis = (lst.get("SavingBasis") or {}).get("Amount")
        title = ((info.get("Title") or {}).get("DisplayValue")) or ""
        return Offer(
            source="amazon",
            item_id=item["ASIN"],
            title=f"{title} [{brand}]" if brand and brand.lower() not in title.lower() else title,
            price=float(price),
            original_price=float(basis) if basis else None,
            url=item.get("DetailPageURL", ""),
            seller=merchant,
            official_store=bool(merchant and merchant.lower().startswith("amazon")),
            image=((((item.get("Images") or {}).get("Primary")) or {}).get("Medium") or {}).get("URL"),
        )
