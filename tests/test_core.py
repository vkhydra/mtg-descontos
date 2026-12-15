import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from mtgdeals.amazon import sign_v4
from mtgdeals.cli import main
from mtgdeals.models import Offer
from mtgdeals.store import PriceStore

FIX = str(Path(__file__).resolve().parent.parent / "fixtures")


class TestOffer(unittest.TestCase):
    def test_discounts(self):
        o = Offer("amazon", "X", "t", price=80, url="u", original_price=100)
        self.assertEqual(o.listed_discount, 20.0)
        o.history_median = 160
        self.assertEqual(o.history_discount, 50.0)
        self.assertEqual(o.best_discount, 50.0)


class TestStore(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            s = PriceStore(f"{d}/p.db")
            for p in (100, 120, 110):
                s.record([Offer("mercadolivre", "MLB1", "t", price=p, url="u")])
            o = Offer("mercadolivre", "MLB1", "t", price=90, url="u")
            s.enrich([o])
            self.assertEqual(o.history_median, 110)
            self.assertTrue(o.is_all_time_low)


class TestSigV4(unittest.TestCase):
    def test_deterministic(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        h1 = sign_v4("AK", "SK", "{}", now)
        h2 = sign_v4("AK", "SK", "{}", now)
        self.assertEqual(h1["Authorization"], h2["Authorization"])
        self.assertIn("SignedHeaders=content-encoding;content-type;host;x-amz-date;x-amz-target", h1["Authorization"])


class TestDemo(unittest.TestCase):
    def test_demo_run(self):
        with tempfile.TemporaryDirectory() as d:
            out = f"{d}/r.html"
            self.assertEqual(main(["--demo", FIX, "--db", f"{d}/p.db", "--html", out, "--json", f"{d}/r.json"]), 0)
            import json
            data = json.loads(Path(f"{d}/r.json").read_text())
            ids = {o["item_id"] for o in data}
            self.assertIn("MLB0000000001", ids)
            self.assertNotIn("MLB0000000003", ids)   # carta avulsa
            self.assertNotIn("B000000003", ids)      # pokemon
            self.assertNotIn("MLB0000000005", ids)   # sem desconto


if __name__ == "__main__":
    unittest.main()
