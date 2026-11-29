import json
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] 

VALID_WORDS = BACKEND / "data" / "valid_words.json"

BANNED_WORDS = BACKEND / "word_lists" / "banned_words.txt"
BANNED_WORDS_OUT = BACKEND / "data" / "banned_words.json"

ALLOWED = BACKEND/ "word_lists" / "allowed_words_for_player.txt"
ALLOWED_OUT = BACKEND / "data" / "allowed_words_for_player.json"

ADDITIONAL = BACKEND / "word_lists" / "additional_words.txt"


def read_word_file(path):
    """Lowercased single words from a text file, one per line.
    isalpha() drops phrases, symbols, digits and emoji, which can never
    be a single word in the chain."""
    if not path.exists():
        return set()
    lines = path.read_text(encoding="utf8").splitlines()
    return {line.strip().lower() for line in lines if line.strip().isalpha()}


def valid_banned_words():
    """Words that the SCOWL build already flagged with b."""
    data = json.loads(VALID_WORDS.read_text(encoding="utf8"))
    words = data["words"]
    return {
        word["w"].lower()
        for letter in words.values()
        for word in letter
        if word.get("b")
    }


def main():
    valid_banned = valid_banned_words()
    banned_words = read_word_file(BANNED_WORDS)
    #words in allowed act as normal words for the player, but the enemy will not be allowed to choose these words
    allowed = read_word_file(ALLOWED)
    #act as normal words for both sides
    additional = read_word_file(ADDITIONAL)

    flagged = valid_banned | banned_words
    banned = sorted(flagged - allowed - additional)
    allowed_words = sorted((flagged & allowed) - additional)

    BANNED_WORDS_OUT.write_text(json.dumps(banned, indent=2), encoding="utf8")
    ALLOWED_OUT.write_text(json.dumps(allowed_words, indent=2), encoding="utf8")

    print(f"Valid Banned flagged: {len(valid_banned)}")
    print(f"LDNOOBW single words: {len(banned_words)}")
    print(f"Overlap (SCOWL and LDNOOBW): {len(valid_banned & banned_words)}")
    print(f"Unbanned by additional words: {len(flagged & additional)}")
    print(f"Allowed (player ok, enemy avoids): {len(allowed_words)}")
    print(f"Total banned written: {len(banned)}")


if __name__ == "__main__":
    main()