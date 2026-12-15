from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

USER_AGENT = "mtg-descontos/0.1"


class HttpError(RuntimeError):
    def __init__(self, status: int, body: str, url: str):
        super().__init__(f"HTTP {status} em {url}: {body[:300]}")
        self.status = status
        self.body = body


def request_json(url: str, *, method: str = "GET", headers: dict | None = None,
                 data: bytes | None = None, retries: int = 3, timeout: float = 20) -> dict:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if e.code in (429, 500, 502, 503) and attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise HttpError(e.code, body, url) from None
        except urllib.error.URLError:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError("unreachable")
