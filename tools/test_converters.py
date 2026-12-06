"""保存した公式順位表の再現と、不完全・凍結データの拒否を確認する。"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bs4 import BeautifulSoup

from convert_regional import domjudge_cell, nerc_cell, parse_domjudge, parse_nerc
from convert_scoreboard import parse_kattis


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "2026-2027"


class ConverterTests(unittest.TestCase):
    def soup(self, path):
        return BeautifulSoup((SOURCE / path).read_bytes(), "html.parser")

    def test_imported_snapshots_reproduce_json(self):
        manifest = json.loads((SOURCE / "imports.json").read_text())
        counts = {
            "2026_jakarta": 80, "2026_nwerc": 139, "2026_ural": 68,
            "2026_northwestern_russia": 119, "2026_kazakhstan": 170,
            "2026_belarus": 60, "2026_southern_volga_russia": 90,
            "2026_mid_central_d1": 37, "2026_rocky_mountain_d1": 38,
            "2026_mid_atlantic_d1": 64, "2026_mid_atlantic_d2": 53,
            "2026_south_central_d1": 41, "2026_south_central_d2": 26,
            "2026_southeast_d1": 57, "2026_southeast_d2": 24,
            "2026_yokohama": 61,
        }
        seen = set()
        with tempfile.TemporaryDirectory() as directory:
            for entry in manifest["contests"]:
                if entry["status"] != "imported":
                    continue
                with self.subTest(contest=entry["id"]):
                    seen.add(entry["id"])
                    script = "convert_scoreboard.py" if entry["format"] == "kattis" else "convert_regional.py"
                    output = Path(directory) / "standings.json"
                    command = [
                        sys.executable, "-B", str(ROOT / "tools" / script), entry["format"],
                        str(SOURCE / entry["source_file"]), str(output),
                    ]
                    if entry["format"] == "yokohama":
                        command = [sys.executable, "-B", str(ROOT / "tools/yokohama.py"),
                                   "--year", "2026", "--input", str(SOURCE / entry["source_file"]),
                                   "--output", str(output)]
                    subprocess.run(command, check=True, capture_output=True)
                    actual = json.loads(output.read_text())
                    expected = json.loads((ROOT / "json" / f"standings_{entry['id']}.json").read_text())
                    self.assertEqual(expected, actual)
                    self.assertEqual(counts[entry["id"]], len(actual["StandingsData"]))
        self.assertEqual(set(counts), seen)

    def test_existing_kattis_snapshot_unchanged(self):
        soup = self.soup("north-america/2026_north_central/scoreboard.html")
        problems, rows = parse_kattis(soup)
        original = json.loads((ROOT / "json" / "standings_2026_north_central.json").read_text())
        self.assertEqual(original["ContestData"]["TaskInfo"], problems)
        self.assertEqual(original["StandingsData"], list(rows.values()))

    def test_frozen_kattis_is_rejected(self):
        soup = self.soup("north-america/2026_mid_central_d2/scoreboard.html")
        with self.assertRaisesRegex(ValueError, "凍結"):
            parse_kattis(soup)

    def test_domjudge_ties_and_names(self):
        soup = self.soup("asia-pacific/2026_jakarta/scoreboard.html")
        _, rows = parse_domjudge(soup)
        by_name = {entry["TeamName"]: entry for entry in rows.values()}
        self.assertEqual(74, by_name["Mie Ayam Euler"]["Rank"])
        self.assertEqual(74, by_name["Git Gud"]["Rank"])
        self.assertEqual("National Taiwan University", by_name["theseus_advantage"]["University"])
        self.assertNotIn("Foreign Participants", by_name)

    def test_domjudge_missing_rows_is_rejected(self):
        soup = self.soup("asia-pacific/2026_jakarta/scoreboard.html")
        soup.select_one("table.main-scoreboard tbody tr[data-team-id]").decompose()
        with self.assertRaisesRegex(ValueError, "サマリー"):
            parse_domjudge(soup)

    def test_pending_and_time_units(self):
        with self.assertRaises(ValueError):
            domjudge_cell(BeautifulSoup('<td><div class="score_pending">1</div></td>', "html.parser"))
        cell = BeautifulSoup("<td>+6 <s>175:53</s></td>", "html.parser")
        self.assertEqual({"Elapsed": 175, "Score": 1, "Penalty": 6}, nerc_cell(cell))

    def test_nerc_incomplete_row_is_rejected(self):
        soup = self.soup("northern-eurasia/2026_ural/scoreboard.html")
        soup.select_one("table.standings tbody tr td.penalty").decompose()
        with self.assertRaisesRegex(ValueError, "不完全なチーム行"):
            parse_nerc(soup)

    def test_truncated_download_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "truncated.html"
            path.write_bytes((SOURCE / "northern-eurasia/2026_ural/scoreboard.html").read_bytes()[:5000])
            output = Path(directory) / "standings.json"
            run = subprocess.run([
                sys.executable, "-B", str(ROOT / "tools" / "convert_regional.py"),
                "nerc", str(path), str(output),
            ], capture_output=True, text=True)
            self.assertNotEqual(0, run.returncode)
            self.assertIn("途中で切れ", run.stderr)
            self.assertFalse(output.exists())

    def test_yokohama_frozen_snapshot_is_rejected(self):
        frozen = SOURCE / "asia-pacific/2026_yokohama/snapshots/2026-12-06T042750Z/scoreboard.html"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "standings.json"
            run = subprocess.run([
                sys.executable, "-B", str(ROOT / "tools/yokohama.py"), "--year", "2026",
                "--input", str(frozen), "--output", str(output),
            ], capture_output=True, text=True)
            self.assertNotEqual(0, run.returncode)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
