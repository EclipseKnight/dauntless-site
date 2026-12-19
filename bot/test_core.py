#!/usr/bin/env python3
import json
import tempfile
import unittest
from pathlib import Path

import core

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
CHANGELOG = SITE / "changelog.html"


def sample(**over):
    raw = {
        "online": True, "supportedBuildChangelist": 647472, "players": 0,
        "worlds": {"ramsgate": True, "trainingDojo": True, "ready": 2, "known": True},
        "observedAt": "2026-12-19T18:15:35.548Z",
    }
    raw.update(over)
    return raw


class CoreTests(unittest.TestCase):
    def test_online_view(self):
        v = core.status_view(sample(players=3))
        self.assertEqual(v["state"], "online")
        self.assertEqual(v["color"], "ok")
        self.assertEqual(v["players"], 3)
        self.assertEqual(v["ramsgate_word"], "up")
        self.assertEqual(v["dojo_word"], "up")
        self.assertIn("2/2", v["summary"] + str(v["worlds_ready"]))

    def test_degraded_and_offline(self):
        bad_world = core.status_view(sample(worlds={"ramsgate": True, "trainingDojo": False, "ready": 1, "known": True}))
        self.assertEqual(bad_world["state"], "degraded")
        self.assertEqual(bad_world["ramsgate_word"], "up")
        self.assertEqual(bad_world["dojo_word"], "down")
        offline = core.status_view(sample(online=False, worlds={"ramsgate": False, "trainingDojo": False, "ready": 0, "known": True}))
        self.assertEqual(offline["state"], "offline")
        self.assertEqual(offline["color"], "bad")

    def test_unknown_worlds_do_not_claim_degraded(self):
        v = core.status_view(sample(worlds={"ramsgate": False, "trainingDojo": False, "ready": 0, "known": False}))
        self.assertEqual(v["state"], "online")
        self.assertEqual(v["ramsgate_word"], "unknown")
        self.assertEqual(v["dojo_word"], "unknown")

    def test_transition_key_ignores_player_count(self):
        a = core.transition_key(core.status_view(sample(players=0)))
        b = core.transition_key(core.status_view(sample(players=8)))
        self.assertEqual(a, b)
        c = core.transition_key(core.status_view(sample(online=False)))
        self.assertNotEqual(a, c)

    def test_transition_text(self):
        v = core.status_view(sample())
        self.assertEqual(core.transition_text("offline|False/False|647472", v), "The server is back online.")
        self.assertEqual(core.transition_text("online|True/True|647472", v), "")
        down = core.status_view(sample(online=False))
        self.assertIn("offline", core.transition_text("online|True/True|647472", down))

    def test_status_fixture_payload(self):
        raw = json.loads('{"online": true, "supportedBuildChangelist": 647472, "officialPlay": {"available": true}, "players": 0, "worlds": {"ramsgate": true, "trainingDojo": true, "ready": 2, "known": true}, "observedAt": "2026-12-19T18:15:35.548Z"}')
        v = core.status_view(raw)
        self.assertEqual((v["state"], v["players"], v["worlds_ready"]), ("online", 0, 2))
        self.assertEqual(core.format_observed(v["observedAt"]), "2026-12-19 18:15:35 UTC")

    @unittest.skipUnless(CHANGELOG.exists(), "site changelog is not deployed next to the bot")
    def test_parse_current_changelog(self):
        page = CHANGELOG.read_text()
        entries = core.parse_changelog_entries(page, limit=20)
        self.assertGreaterEqual(len(entries), 10)
        self.assertIn("19 Dec 2026", entries[0]["when"])
        self.assertTrue(any("Status, rules and FAQ" in e["text"] for e in entries[:5]))
        self.assertNotIn("<", entries[0]["text"])
        self.assertEqual(len(entries[0]["signature"]), 16)

    @unittest.skipUnless(CHANGELOG.exists(), "site changelog is not deployed next to the bot")
    def test_new_changelog_entries(self):
        entries = core.parse_changelog_entries(CHANGELOG.read_text(), limit=5)
        self.assertEqual(core.new_changelog_entries(entries, None), [])
        self.assertEqual(core.new_changelog_entries(entries, entries[0]["signature"]), [])
        fresh = core.new_changelog_entries(entries, entries[2]["signature"])
        self.assertEqual([e["signature"] for e in fresh], [entries[0]["signature"], entries[1]["signature"]])

    def test_state_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "nested" / "state.json"
            self.assertEqual(core.load_state(p), {})
            core.save_state({"status": "online|True/True|647472", "changelog": "abc"}, p)
            self.assertEqual(core.load_state(p)["changelog"], "abc")


if __name__ == "__main__":
    unittest.main()
