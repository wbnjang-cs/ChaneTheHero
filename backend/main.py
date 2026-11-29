from fastapi import FastAPI
from pathlib import Path
import json
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

BACKEND = Path(__file__).resolve().parent
VALID_LOCATION = BACKEND / "data" / "valid_words.json"
ALLOWED_LOCATION = BACKEND / "data" / "allowed_words_for_player.json"
BANNED_LOCATION = BACKEND / "data" / "banned_words.json"

with open(VALID_LOCATION, encoding="utf8") as f:
    valid_data = json.load(f)

with open(ALLOWED_LOCATION, encoding="utf8") as f:
    allowed_data = json.load(f)

with open(BANNED_LOCATION, encoding="utf8") as f:
    banned_data = json.load(f)

@app.get("/wordSets/valid")
def get_valid_words():
    return valid_data

@app.get("/wordSets/allowed")
def get_allowed_words():
    return allowed_data

@app.get("/wordSets/banned")
def get_banned_words():
    return banned_data