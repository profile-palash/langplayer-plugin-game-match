# Match Game for LangPlayer

Match each saved word with its meaning. Each round uses four of your
saved words, with the sentence you saved each word from.

Install it from LangPlayer's add-ons list, then open **Practice** and
choose the **Match Game** tab. The tab only appears when this add-on
is installed.

## Settings

- **Meanings from** — Mixed (dictionary meaning first, AI meaning when
  there is no dictionary meaning), AI meaning only, or Dictionary
  meaning only.

You need at least 4 saved words with meanings to play.

## How it works

LangPlayer sends this add-on your saved words (the ones matching the
filter you picked in Practice) and it sends back one round: four
word/meaning pairs. It never uses the network and never writes files.

## For developers

This is a LangPlayer word-game add-on (contract v1). LangPlayer runs
`python main.py`, sends one JSON request on stdin and reads one JSON
response from stdout:

- `{"action": "setup"}` → `{"ok": true}`
- `{"action": "round", "game": "match", "filter": {...},
  "avoidIds": [...], "words": [...], "settings": {...}}` →
  `{"ok": true, "kind": "match", "pairs": [{"id", "word", "meaning",
  "source": "dictionary"|"ai", "cue"} × 4]}`, or
  `{"ok": false, "error": "not-enough-words", "message": "..."}`.

Each word in `words` has `id`, `word`, `cues` (up to 5 saved
sentences), `dictDefinition`, `aiContextDefinition`, `translation`,
`ipa`, `language`, `status`, `correctCount`, `wrongCount`,
`consecutiveCorrect` and `savedAt`. `avoidIds` lists words used in
recent rounds; prefer other words when the pool allows.

The manifest (`plugin.json`) declares `"type": "word-game"` and
`"game": {"kind": "match", "tab": "Match Game", "description": "..."}`.

Run the tests with `python3 -m unittest test_plugin -v`.
Build a release zip with `python3 make_release.py` (writes the zip and
`latest.json` with its SHA-256).

## Licence

MIT — see [LICENSE](LICENSE).

## Add-on contract

`plugin.json` declares this add-on's category, capabilities,
languages/hosts, sign-in needs, setup and settings schema version 2
for LangPlayer's pluggable add-on core. The older fields stay, so
LangPlayer 0.1.16 keeps working with it.
