#!/usr/bin/env python3
# Match Game - a LangPlayer word-game add-on.
#
# Contract v1: LangPlayer sends one JSON request on stdin and this
# add-on prints one JSON response on stdout.
#   {"action": "setup"}  -> {"ok": true}
#   {"action": "round", "words": [...], "avoidIds": [...],
#    "settings": {...}}  -> one game round (see README.md)
# Read-only: no network, no files written, no permissions needed.

import json
import random
import sys

MAX_INPUT_BYTES = 4_000_000
MAX_WORDS = 5000


def clean_text(value, limit):
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def clean_count(value):
    if isinstance(value, bool):
        return 0
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(number, 1_000_000_000))


def clean_id(value, fallback):
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip():
        return value.strip()[:100]
    return fallback


def clean_words(raw):
    words = []
    if not isinstance(raw, list):
        return words
    for index, item in enumerate(raw[:MAX_WORDS]):
        if not isinstance(item, dict):
            continue
        word = clean_text(item.get("word"), 200)
        if not word:
            continue
        cues = []
        if isinstance(item.get("cues"), list):
            for cue in item["cues"][:5]:
                text = clean_text(cue, 1000)
                if text:
                    cues.append(text)
        words.append({
            "id": clean_id(item.get("id"), index + 1),
            "word": word,
            "cues": cues,
            "dictDefinition": clean_text(item.get("dictDefinition"), 2000),
            "aiContextDefinition": clean_text(
                item.get("aiContextDefinition"), 2000),
            "translation": clean_text(item.get("translation"), 500),
            "ipa": clean_text(item.get("ipa"), 200),
            "language": clean_text(item.get("language"), 50),
            "status": clean_text(item.get("status"), 50),
            "correctCount": clean_count(item.get("correctCount")),
            "wrongCount": clean_count(item.get("wrongCount")),
            "consecutiveCorrect": clean_count(
                item.get("consecutiveCorrect")),
            "savedAt": clean_text(item.get("savedAt"), 100),
        })
    return words


def meaning_for(word, mode):
    # Returns (meaning, source). Modes: "ai" and "dictionary" use only
    # that meaning; "mixed" prefers the AI meaning, falling back to the
    # dictionary (the built-in Match Game behaviour before #135).
    ai = word["aiContextDefinition"]
    dictionary = word["dictDefinition"]
    if mode == "ai":
        return (ai, "ai") if ai else ("", "")
    if mode == "dictionary":
        return (dictionary, "dictionary") if dictionary else ("", "")
    if ai:
        return ai, "ai"
    return (dictionary, "dictionary") if dictionary else ("", "")


def candidates(words, mode):
    result = []
    for word in words:
        meaning, source = meaning_for(word, mode)
        if meaning:
            result.append((word, meaning, source))
    return result


def shuffled_preferred(items, avoid_ids, id_of):
    # Words the host asked to avoid come last, so a fresh round prefers
    # other words but can still use them when the pool is small.
    avoid = {str(value) for value in avoid_ids}
    preferred = [i for i in items if str(id_of(i)) not in avoid]
    rest = [i for i in items if str(id_of(i)) in avoid]
    random.shuffle(preferred)
    random.shuffle(rest)
    return preferred + rest


def first_cue(word):
    return word["cues"][0] if word["cues"] else ""


def fail(error, message):
    return {"ok": False, "error": error, "message": message}


def handle(request):
    if not isinstance(request, dict):
        return fail("bad-request", "Request must be a JSON object.")
    action = request.get("action")
    if action == "setup":
        return {"ok": True}
    if action != "round":
        return fail("unknown-action", "Unknown action.")
    words = clean_words(request.get("words"))
    avoid_ids = request.get("avoidIds")
    if not isinstance(avoid_ids, list):
        avoid_ids = []
    avoid_ids = avoid_ids[:MAX_WORDS]
    settings = request.get("settings")
    if not isinstance(settings, dict):
        settings = {}
    return build_round(words, avoid_ids, settings)


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            response = fail("too-large", "Request is too large.")
        else:
            response = handle(json.loads(raw.decode("utf-8")))
    except Exception:
        response = fail("bad-request", "Could not read the request.")
    sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
    return 0



def build_round(words, avoid_ids, settings):
    mode = settings.get("meaningSource")
    if mode not in ("mixed", "ai", "dictionary"):
        mode = "mixed"
    pool = shuffled_preferred(
        candidates(words, mode), avoid_ids, lambda item: item[0]["id"])
    pairs = []
    seen_words = set()
    seen_meanings = set()
    for word, meaning, source in pool:
        if word["word"].casefold() in seen_words:
            continue
        if meaning.casefold() in seen_meanings:
            continue
        seen_words.add(word["word"].casefold())
        seen_meanings.add(meaning.casefold())
        pairs.append({
            "id": word["id"],
            "word": word["word"],
            "meaning": meaning,
            "source": source,
            "cue": first_cue(word),
        })
        if len(pairs) == 4:
            break
    if len(pairs) < 4:
        return fail(
            "not-enough-words",
            "Save at least 4 words with meanings to play Match Game.")
    random.shuffle(pairs)
    return {"ok": True, "kind": "match", "pairs": pairs}


if __name__ == "__main__":
    sys.exit(main())
