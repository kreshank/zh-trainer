import time
from typing import Dict, List, Any, Optional

INTERVALS_DAYS = {
    "again": 10 / (24 * 60),  # 10 minutes
    "hard": 1,
    "good": 3,
    "easy": 7,
}
DEFAULT_EASE = 2.5
SECONDS_PER_DAY = 24 * 60 * 60


def get_next_phrase(
    phrases: List[Dict[str, Any]], srs_data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Return the phrase with the earliest due time (due now or soonest in future)."""
    if not phrases:
        return None
    now = time.time()
    best_phrase = None
    best_due = float("inf")
    for p in phrases:
        pid = p["id"]
        due = srs_data.get(pid, {}).get("due", 0)
        if due <= 0:
            due = 0  # new card: due now
        if due < best_due:
            best_due = due
            best_phrase = p
    return best_phrase


def update_card(
    srs_data: Dict[str, Any], phrase_id: str, grade: str
) -> Dict[str, Any]:
    """Update SRS card for phrase_id with grade; return updated srs_data (mutates in place)."""
    grade = grade.lower()
    if grade not in INTERVALS_DAYS:
        return srs_data
    now = time.time()
    card = srs_data.get(phrase_id)
    if not card:
        card = {"due": now, "interval": 0, "ease": DEFAULT_EASE, "history": []}
        srs_data[phrase_id] = card
    base = INTERVALS_DAYS[grade]
    if card["interval"] > 0:
        interval_days = card["interval"] * card["ease"]
    else:
        interval_days = base
    card["interval"] = interval_days
    card["due"] = now + interval_days * SECONDS_PER_DAY
    if grade == "again":
        card["ease"] = max(1.3, card["ease"] - 0.15)
    elif grade == "hard":
        card["ease"] = max(1.3, card["ease"] - 0.05)
    elif grade == "easy":
        card["ease"] = min(2.5, card["ease"] + 0.15)
    card["history"] = card.get("history", []) + [
        {"time": now, "grade": grade, "interval": interval_days}
    ]
    return srs_data
