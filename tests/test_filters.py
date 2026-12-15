import unittest

from mtgdeals.filters import classify


class TestClassify(unittest.TestCase):
    def test_accepts_sealed(self):
        cases = {
            "Magic The Gathering Foundations Play Booster Box 36 Boosters": "Booster Box",
            "Caixa de Boosters Magic Bloomburrow": "Booster Box",
            "MTG Duskmourn Collector Booster Box": "Collector Booster Box",
            "Magic Collector Booster Tarkir": "Collector Booster",
            "Bundle Magic Duskmourn Português": "Bundle",
            "Deck Commander Magic Aetherdrift": "Commander Deck",
            "Magic: The Gathering Kit Inicial 2025": "Starter / Kit",
            "Secret Lair Drop MTG Lacrado": "Secret Lair",
            "Booster Magic Foundations Unidade": "Booster",
        }
        for title, cat in cases.items():
            with self.subTest(title=title):
                self.assertEqual(classify(title), cat)

    def test_rejects_noise(self):
        for title in [
            "Carta Avulsa Magic Sheoldred Foil",
            "Lote 100 Cartas Magic Aleatórias Comuns",
            "Sleeves Dragon Shield Matte Magic",
            "Pokémon TCG Booster Box",
            "Booster Box Yu-Gi-Oh",
            "Magic Bundle Aberto Sem Lacre",
            "Proxy Magic Commander Deck",
            "Booster Box genérico",  # sem marca
        ]:
            with self.subTest(title=title):
                self.assertIsNone(classify(title))

    def test_brand_from_field(self):
        self.assertEqual(classify("Edge of Eternities Bundle", brand="Magic: The Gathering"), "Bundle")


if __name__ == "__main__":
    unittest.main()
