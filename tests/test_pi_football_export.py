"""Offline regression tests for the verified local football export."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import football_competitions as fc
spec = importlib.util.spec_from_file_location("pi_public_sync_football", SCRIPTS / "pi_public_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class VerifiedFootballExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.source = root / "public/fussball-live/fussball_live_data.json"
        self.target = root / "repo/data/fussball_live_data.json"
        self.source.parent.mkdir(parents=True)
        self.target.parent.mkdir(parents=True)
        for attr, value in (("PI_PUBLIC", root / "public"), ("REPO", root / "repo")):
            p = patch.object(sync, attr, value)
            p.start()
            self.addCleanup(p.stop)
        self.data = {"generated_at": "2026-12-17T10:40:16+01:00", "field_competitions_verified": True, "teams": []}
        for i in range(1, 11):
            rows = [dict(place=j, team=f"Team {j}", games=1, points=3, won=1, draw=0, lost=0, goals="2:0", private="omit") for j in range(1, 9)]
            self.data["teams"].append(dict(display_name=f"tus BERNE {i}.D", league_line="U12-KL 09 Herbst · Saison 26/27", table=rows, table_verified=True, table_source=f"https://www.fussball.de/spieltagsuebersicht/team-{i}/-/staffel/id-{i}", id="private", last_game={"home": "tus BERNE", "status": "ABGESETZT", "url": "private"}, next_game=None))
        self.data["teams"][2]["table"] = [dict(place=j, team=f"Team {j}", games=1, points=3, goal_difference=-2) for j in range(1, 9)]

    def export(self):
        self.source.write_text(json.dumps(self.data), encoding="utf-8")
        return sync.football_export()

    def test_direct_without_network_and_private_fields(self):
        with patch.object(fc, "production_get", side_effect=AssertionError("network")), patch.object(fc, "update_tables", side_effect=AssertionError("duplicate lookup")):
            target, payload, count = self.export()
        out = json.loads(payload)
        self.assertEqual((target, count), (self.target, 10))
        self.assertEqual(out["teams"][2]["table"], self.data["teams"][2]["table"])
        self.assertEqual(out["teams"][0]["last_game"], {"home": "tus BERNE", "status": "ABGESETZT"})
        self.assertNotIn("id", out["teams"][0])
        self.assertNotIn("private", out["teams"][0]["table"][0])
        self.assertTrue(out["teams"][0]["table_verified"])
        self.assertEqual(out["teams"][0]["table_source"], self.data["teams"][0]["table_source"])
        self.assertFalse(target.exists())

    def test_invalid_verified_team_never_falls_back(self):
        self.data["teams"][0]["table_verified"] = False
        with patch.object(fc, "update_tables", side_effect=AssertionError("unexpected fallback")):
            with self.assertRaises(ValueError):
                self.export()

    def test_duplicate_team_rejected(self):
        self.data["teams"][1]["display_name"] = self.data["teams"][0]["display_name"]
        with self.assertRaises(ValueError):
            self.export()

    def test_foreign_source_rejected(self):
        self.data["teams"][0]["table_source"] = "https://example.com/spieltagsuebersicht/x/staffel/y"
        with self.assertRaises(ValueError):
            self.export()

    def test_missing_winter_field_rejected(self):
        del self.data["teams"][2]["table"][0]["goal_difference"]
        with self.assertRaises(ValueError):
            self.export()

    def test_mixed_seasons_rejected(self):
        self.data["teams"][1]["league_line"] = "U12-KL 09 Herbst · Saison 25/26"
        with self.assertRaises(ValueError):
            self.export()

    def test_invalid_marker_rejected(self):
        self.data["field_competitions_verified"] = False
        with self.assertRaises(ValueError):
            self.export()

    def test_legacy_fallback_remains_available(self):
        del self.data["field_competitions_verified"]
        def fallback(new, old, get):
            new["teams"].append(dict(display_name="tus BERNE 11.D", table=[]))
            return new
        with patch.object(fc, "update_tables", side_effect=fallback) as mock:
            _, payload, count = self.export()
        mock.assert_called_once()
        self.assertEqual(count, 11)
        self.assertEqual(len(json.loads(payload)["teams"]), count)

    def test_unchanged_data_keeps_timestamp(self):
        _, payload, _ = self.export()
        self.target.write_bytes(payload)
        self.data["generated_at"] = "2026-12-17T10:50:16+01:00"
        _, updated, _ = self.export()
        self.assertEqual(updated, payload)


if __name__ == "__main__":
    unittest.main()
