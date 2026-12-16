import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mtgdeals import cli, watchlist
from mtgdeals.models import Offer
from mtgdeals.store import PriceStore
from mtgdeals.telegram import format_offer

FIX = str(Path(__file__).resolve().parent.parent / "fixtures")


def offer(price, item="MLB1", title="Magic Edge of Eternities Bundle"):
    return Offer("mercadolivre", item, title, price=price, url="https://x/MLB1", original_price=400)


class TestWatchlist(unittest.TestCase):
    def test_load_and_match(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "w.toml"
            f.write_text('[[desejo]]\nbusca = "edge of eternities bundle"\ncontem = ["Edge of Eternities", "bundle"]\npreco_max = 280\n')
            wishes = watchlist.load(str(f))
            cheap, pricey, other = offer(270), offer(300, "MLB2"), offer(100, "MLB3", "Magic Foundations Bundle")
            watchlist.apply(wishes, [cheap, pricey, other])
            self.assertEqual(cheap.wish, "edge of eternities bundle")
            self.assertIsNone(pricey.wish)
            self.assertIsNone(other.wish)


class TestNotifyDedup(unittest.TestCase):
    def test_only_new_or_cheaper(self):
        with tempfile.TemporaryDirectory() as d:
            s = PriceStore(f"{d}/p.db")
            o = offer(300)
            self.assertTrue(s.should_notify(o))
            s.mark_notified(o)
            self.assertFalse(s.should_notify(offer(299)))   # caiu menos de 3%
            self.assertTrue(s.should_notify(offer(280)))    # caiu mais de 3%


class TestFormat(unittest.TestCase):
    def test_message(self):
        o = offer(300)
        o.title = "Bundle <Magic> & cia"
        msg = format_offer(o)
        self.assertIn("-25%", msg)
        self.assertIn("&lt;Magic&gt; &amp; cia", msg)
        self.assertIn("R$ 300,00", msg)


class TestCliNotify(unittest.TestCase):
    def test_sends_once(self):
        sent = []
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "1"}), \
             mock.patch("mtgdeals.telegram.Telegram.send", lambda self, text: sent.append(text)):
            args = ["--demo", FIX, "--db", f"{d}/p.db", "--html", "", "--wishlist", f"{d}/none.toml", "--notify"]
            cli.main(args)
            first = len(sent)
            cli.main(args)
            self.assertEqual(first, 5)
            self.assertEqual(len(sent), first)  # segunda execução não repete


if __name__ == "__main__":
    unittest.main()
