"""Mercado Livre (MLB) via API oficial.

A busca pública (/sites/MLB/search) passou a exigir token. Usamos o fluxo
client_credentials com o App ID / Secret de uma aplicação criada em
https://developers.mercadolivre.com.br/devcenter
"""
from __future__ import annotations

import os
import time
import urllib.parse

from .http import request_json
from .models import Offer

API = "https://api.mercadolibre.com"


class MercadoLivre:
    name = "mercadolivre"

    def __init__(self, client_id: str | None = None, client_secret: str | None = None,
                 access_token: str | None = None):
        self.client_id = client_id or os.getenv("MELI_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("MELI_CLIENT_SECRET")
        self._token = access_token or os.getenv("MELI_ACCESS_TOKEN")
        self._token_exp = float("inf") if self._token else 0.0

    @property
    def configured(self) -> bool:
        return bool(self._token or (self.client_id and self.client_secret))

    def _auth_header(self) -> dict:
        if not self._token or time.time() > self._token_exp - 60:
            data = urllib.parse.urlencode({
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }).encode()
            r = request_json(f"{API}/oauth/token", method="POST", data=data,
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
            self._token = r["access_token"]
            self._token_exp = time.time() + r.get("expires_in", 21600)
        return {"Authorization": f"Bearer {self._token}"}

    def search(self, query: str, pages: int = 2, per_page: int = 50) -> list[Offer]:
        offers: list[Offer] = []
        for page in range(pages):
            params = urllib.parse.urlencode({
                "q": query, "condition": "new", "limit": per_page, "offset": page * per_page,
            })
            data = request_json(f"{API}/sites/MLB/search?{params}", headers=self._auth_header())
            results = data.get("results", [])
            offers.extend(self.parse(r) for r in results)
            if len(results) < per_page:
                break
        return offers

    @staticmethod
    def parse(r: dict) -> Offer:
        seller = r.get("seller") or {}
        return Offer(
            source="mercadolivre",
            item_id=r["id"],
            title=r.get("title", ""),
            price=float(r.get("price") or 0),
            original_price=float(r["original_price"]) if r.get("original_price") else None,
            url=r.get("permalink", ""),
            seller=seller.get("nickname") or (str(seller["id"]) if seller.get("id") else None),
            official_store=bool(r.get("official_store_id")),
            image=r.get("thumbnail"),
        )
