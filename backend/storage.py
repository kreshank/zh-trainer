import json
from pathlib import Path
from typing import Dict, List, Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PHRASES_FILE = DATA_DIR / "phrases.jsonl"
SRS_FILE = DATA_DIR / "srs.json"


def load_phrases() -> List[Dict[str, Any]]:
    """Load phrases from phrases.jsonl file."""
    phrases = []
    if PHRASES_FILE.exists():
        with open(PHRASES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    phrases.append(json.loads(line))
    return phrases


def load_srs() -> Dict[str, Any]:
    """Load SRS data from srs.json, create if doesn't exist."""
    if SRS_FILE.exists():
        with open(SRS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    srs_data = {}
    save_srs(srs_data)
    return srs_data


def save_srs(srs_data: Dict[str, Any]) -> None:
    """Save SRS data to srs.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SRS_FILE, "w", encoding="utf-8") as f:
        json.dump(srs_data, f, indent=2, ensure_ascii=False)
