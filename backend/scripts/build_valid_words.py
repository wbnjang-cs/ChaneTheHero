import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

# scowl.db lives in projects\scowl, three folders above this file's parent
SCOWL_DB = Path(__file__).resolve().parents[1] / "scowl" / "scowl.db"
HERE = Path(__file__).resolve().parent
EXTRAS_FILE = HERE / "extras.txt"
BANNED_FILE = HERE / "banned.txt"

VALID_WORDS_OUT = Path(__file__).resolve().parents[1] / "data" / "valid_words.json"

MAX_SIZE = 85
EXTRA_SIZE = 50
MIN_LEN = 3
NON_WORD_POS = {"pre", "suf", "abbr", "we", "s", ""}

QUERY = """
select word, min(size) as size, group_concat(distinct base_pos) as poses,
        max(usage_note like 'vulgar%' or usage_note like 'offensive%') as banned
from scowl_v0
where size <= ?
  and variant_level <= 1
  and spelling in ('_', 'A')
  and region in ('', 'US')
  and category = ''
  and word not glob '*[^a-zA-Z]*'
group by word
"""


def load_rows():
    conn = sqlite3.connect(SCOWL_DB)
    rows = conn.execute(QUERY, (MAX_SIZE,)).fetchall()
    conn.close()
    return rows


def load_word_file(path):
    if not path.exists():
        return set()
    text = path.read_text(encoding="utf-8").split()
    return {w.lower() for w in text if w.isascii() and w.isalpha()}


def is_playable(word, poses):
    if len(word) < MIN_LEN:
        return False
    codes = set(poses.split(","))
    # drop the word only if EVERY code is a non word type
    return not codes <= NON_WORD_POS


def build_index(rows):
    manual_banned = load_word_file(BANNED_FILE)
    manual_added = load_word_file(EXTRAS_FILE)
    seen = {}

    for raw, size, poses, banned in rows:
            w = raw.lower()
            if not is_playable(w, poses):
                continue
            entry = seen.get(w)
            if entry is None:
                entry = {"w": w, "s": size, "p": poses}
                seen[w] = entry
            else:
                entry["s"] = min(entry["s"], size)
                codes = set(entry["p"].split(",")) | set(poses.split(","))
                entry["p"] = ",".join(sorted(codes))
            if banned:
                entry["b"] = 1

    for w in manual_added | manual_banned:
        if w not in seen:
            entry = {"w": w, "s": EXTRA_SIZE, "p": ""}
            if w in manual_banned:
                entry["b"] = 1
            seen[w] = entry

    words = {}
    for entry in seen.values():
        words.setdefault(entry["w"][0], []).append(entry)
    for letter in words:
        words[letter].sort(key=lambda e: (e["s"], e["w"]))
    return words


def write_json(words):
    VALID_WORDS_OUT.parent.mkdir(parents=True, exist_ok=True)
    total = sum(len(v) for v in words.values())
    payload = {
        "info": {"version": 1, "source": "SCOWL ESDB", "max_size": MAX_SIZE, "count": total},
        "words": words,
    }
    with open(VALID_WORDS_OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    return total


def bucket_report(words):
    starts = Counter(w[0] for w in words)
    ends = Counter(w[-1] for w in words)
    print("letter  start  end")
    for letter in sorted(starts, key=starts.get):
        print(f"{letter:>6}  {starts[letter]:>5}  {ends[letter]:>5}")


if __name__ == "__main__":
    words = build_index(load_rows())
    total = write_json(words)
    banned = sum(1 for v in words.values() for e in v if e.get("b"))
    print(total, "words written to", VALID_WORDS_OUT)
    print(banned, "banned words")
    if "--report" in sys.argv:
        bucket_report([e["w"] for v in words.values() for e in v])