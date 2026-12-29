import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))


def sample_words(count=8):
    words = []
    for i in range(1, count + 1):
        words.append({
            "id": i,
            "word": "word%d" % i,
            "cues": ["A sentence with word%d in it." % i],
            "dictDefinition": "dictionary meaning %d" % i,
            "aiContextDefinition": "ai meaning %d" % i,
            "translation": "translation %d" % i,
            "ipa": "",
            "language": "en",
            "status": "learning",
            "correctCount": i,
            "wrongCount": 1,
            "consecutiveCorrect": i % 3,
            "savedAt": "2026-12-30",
        })
    return words


def run_plugin(request):
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "main.py")],
        input=json.dumps(request), capture_output=True, text=True,
        timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def round_request(words=None, settings=None, avoid=None):
    return {
        "action": "round",
        "filter": {"range": "week", "language": "en"},
        "avoidIds": avoid or [],
        "words": sample_words() if words is None else words,
        "settings": settings or {},
    }


class PluginTest:
    def test_setup(self):
        self.assertEqual(run_plugin({"action": "setup"}), {"ok": True})

    def test_unknown_action(self):
        result = run_plugin({"action": "nope"})
        self.assertFalse(result["ok"])

    def test_bad_input(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "main.py")],
            input="not json", capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0)
        self.assertFalse(json.loads(proc.stdout)["ok"])

    def test_manifest(self):
        with open(os.path.join(ROOT, "plugin.json"),
                  encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["apiVersion"], 1)
        self.assertEqual(manifest["type"], "word-game")
        self.assertEqual(manifest["hosts"], [])
        self.assertEqual(manifest["permissions"], [])
        self.assertEqual(manifest["entry"],
                         {"file": "main.py", "type": "python"})
        self.assertIn("game", manifest)


class MatchTest(PluginTest, unittest.TestCase):
    def test_round_has_four_unique_pairs(self):
        result = run_plugin(round_request())
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["kind"], "match")
        pairs = result["pairs"]
        self.assertEqual(len(pairs), 4)
        self.assertEqual(len({p["word"] for p in pairs}), 4)
        self.assertEqual(len({p["meaning"] for p in pairs}), 4)
        for pair in pairs:
            self.assertIn(pair["source"], ("dictionary", "ai"))
            self.assertTrue(pair["cue"])

    def test_meaning_source_ai_and_dictionary(self):
        for mode, source in (("ai", "ai"), ("dictionary", "dictionary")):
            result = run_plugin(
                round_request(settings={"meaningSource": mode}))
            self.assertTrue(result["ok"], result)
            self.assertTrue(
                all(p["source"] == source for p in result["pairs"]))

    def test_avoid_ids_preferred(self):
        result = run_plugin(round_request(avoid=[1, 2, 3, 4]))
        self.assertTrue(result["ok"], result)
        self.assertTrue(
            all(p["id"] not in (1, 2, 3, 4) for p in result["pairs"]))

    def test_not_enough_words(self):
        result = run_plugin(round_request(words=sample_words(3)))
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "not-enough-words")

    def test_duplicate_meanings_not_used_twice(self):
        words = sample_words(6)
        for word in words:
            word["dictDefinition"] = "same meaning"
            word["aiContextDefinition"] = ""
        result = run_plugin(round_request(words=words))
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
