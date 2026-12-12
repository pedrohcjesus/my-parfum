"""Testes do coletor em abas, sem Safari. Rode: python3 -I test-coletar-em-abas.py"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPECIFICATION = importlib.util.spec_from_file_location("collector_module", Path(__file__).with_name("coletar-em-abas.py"))
collector_module = importlib.util.module_from_spec(SPECIFICATION)
SPECIFICATION.loader.exec_module(collector_module)

ADDRESS = "https://www.fragrantica.com/perfume/O-Boticario/Malbec-7355.html"
OTHER_ADDRESS = "https://www.fragrantica.com/perfume/O-Boticario/Malbec-999.html"
DATA = {"titulo": "Malbec O Boticário cologne - a fragrance for men 2004", "url": ADDRESS, "votos_nota": 10,
        "ratings": {"love": 1}, "accords": {"woody": 100}, "reviews": []}


class FakeCollector:
    def __init__(self, outcome):
        self.outcome = outcome
        self.markers = []

    def collect(self, address, marker):
        self.markers.append(marker)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return dict(self.outcome)


class CollectionRunTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        names = collector_module.build_file_names([ADDRESS], "boticario")
        self.repository = collector_module.PerfumeRepository(self.root / "saida", self.root, names)

    def tearDown(self):
        self.folder.cleanup()

    def run_with(self, collector):
        run = collector_module.CollectionRun(collector, self.repository, self.root, 1, sleep=lambda seconds: None)
        return run.run([ADDRESS], 540)

    def test_repeated_names_get_page_number(self):
        names = collector_module.build_file_names([ADDRESS, OTHER_ADDRESS], "boticario")
        self.assertEqual(sorted(names.values()), ["boticario-malbec-7355.json", "boticario-malbec-999.json"])

    def test_saves_record_with_name_year_and_gender(self):
        self.assertEqual(self.run_with(FakeCollector(DATA)), (1, 0, "CONCLUIDO"))
        record = json.loads((self.root / "saida" / "boticario-malbec.json").read_text())
        self.assertEqual((record["nome"], record["ano"], record["genero_marcado"]), ("Malbec", 2004, "male"))

    def test_saved_perfume_is_not_collected_again(self):
        self.run_with(FakeCollector(DATA))
        second = FakeCollector(DATA)
        self.run_with(second)
        self.assertEqual(second.markers, [])

    def test_block_stops_every_worker(self):
        outcome = self.run_with(FakeCollector(collector_module.BlockedError("429")))
        self.assertTrue(outcome[2].startswith("PAROU"))
        self.assertTrue((self.root / "PARAR").exists())

    def test_claimed_by_a_living_worker_is_skipped(self):
        self.assertTrue(self.repository.claim(ADDRESS))
        self.assertFalse(self.repository.claim(ADDRESS))

    def test_empty_sections_are_retried_and_flagged(self):
        collector = FakeCollector({**DATA, "ratings": {}})
        self.run_with(collector)
        self.assertEqual(len(collector.markers), 2)
        self.assertTrue(json.loads((self.root / "saida" / "boticario-malbec.json").read_text())["incompleto"])

    def test_tabs_are_spaced_across_workers(self):
        moments, waits = [100.0], []

        def sleep(seconds):
            waits.append(seconds)
            moments[0] += seconds

        for _ in range(2):
            collector_module.TabThrottle(self.root, 10, clock=lambda: moments[0], sleep=sleep).wait_for_turn()
        self.assertEqual(waits, [10.0])

    def test_block_during_the_wait_opens_no_tab(self):
        opened = []

        class FakeBrowser:
            def open_tab(self, address):
                opened.append(address)

        stop_file = self.root / "PARAR"

        class BlockedWhileWaiting:
            def wait_for_turn(self):
                stop_file.write_text("bloqueio do site: 429")

        collector = collector_module.PerfumeCollector(
            FakeBrowser(), "", "", throttle=BlockedWhileWaiting(), stop_requested=stop_file.exists)
        run = collector_module.CollectionRun(collector, self.repository, self.root, 2, sleep=lambda seconds: None)
        self.assertEqual(run.run([ADDRESS], 540), (0, 0, "PAROU bloqueio do site: 429"))
        self.assertEqual(opened, [])


if __name__ == "__main__":
    unittest.main()
