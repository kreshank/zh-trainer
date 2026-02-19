import re
from difflib import SequenceMatcher
from typing import Dict, List, Any, Optional

import torch


def _cos_sim(a: torch.Tensor, b: torch.Tensor) -> float:
    a_ = a.unsqueeze(0)
    b_ = b.unsqueeze(0)
    return round(float(torch.nn.functional.cosine_similarity(a_, b_)), 4)


def _rescale_similarity(
    raw: float, low: float = 0.40, high: float = 0.88, power: float = 2.0
) -> float:
    """
    Map raw cosine to [0,1] with a power curve so only clearly similar pairs
    score high.
    """
    x = (raw - low) / (high - low) if high > low else 0.0
    x = max(0.0, min(1.0, x))
    return round(x ** power, 4)


def _numbers_in_text(text: str) -> List[str]:
    """Arabic digits and common Chinese number chars."""
    out = []
    for c in text:
        if c in "零一二三四五六七八九十百千万":
            out.append(c)
    out.extend(re.findall(r"\d+", text))
    return out


def _cap_words(text: str) -> List[str]:
    """Capitalized words (simple proper-noun heuristic)."""
    return re.findall(r"\b[A-Z][a-z]+\b", text)


# Threshold: source at or below this length (chars) is "short" → reference-based scoring
SHORT_PHRASE_MAX_LEN = 6

# For short phrases: digit ↔ word equivalence so "3" matches "three"
_DIGIT_TO_WORD = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
}
_WORD_TO_DIGIT = {v: k for k, v in _DIGIT_TO_WORD.items()}


def _norm(s: str) -> str:
    """Normalize for reference comparison: lowercase, single spaces."""
    return " ".join((s or "").lower().split())


def _ref_ratio(a: str, b: str) -> float:
    """Similarity ratio in [0,1] using stdlib SequenceMatcher."""
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return 1.0 if a == b else 0.0
    return SequenceMatcher(None, a, b).ratio()


def _short_ref_match(user: str, ref: str) -> float:
    """
    Score for short phrase: ratio to reference, or 1.0 if digit/word equivalent.
    """
    user, ref = _norm(user), _norm(ref)
    if user == ref:
        return 1.0
    # Digit vs word (e.g. "3" vs "three")
    if ref in _WORD_TO_DIGIT and user == _WORD_TO_DIGIT[ref]:
        return 1.0
    if user in _WORD_TO_DIGIT and ref == _WORD_TO_DIGIT[user]:
        return 1.0
    return _ref_ratio(user, ref)


def score_translation(
    src_zh: str,
    user_en: str,
    mt_en: str,
    embedding_model,
    en_gloss: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Score user translation. Returns score in [0,1], verdict, and reasons.
    embedding_model: from models.load_embedding_model() (e5-small).
    en_gloss: optional reference from phrase data; used for short-phrase path.
    """
    user_en = re.sub(r"\s+", " ", (user_en or "").strip())
    mt_en = (mt_en or "").strip()
    if not user_en:
        return {"score": 0.0, "verdict": "poor", "reasons": ["Empty translation."]}

    # Short phrase path: no embeddings, reference-based only (lightweight)
    if len(src_zh.strip()) <= SHORT_PHRASE_MAX_LEN:
        ref = (en_gloss or mt_en or "").strip()
        score_mt = _short_ref_match(user_en, mt_en) if mt_en else 0.0
        score_gloss = _short_ref_match(user_en, ref) if ref else 0.0
        score = max(score_mt, score_gloss)
        reasons = [
            "Short phrase: scored by match to reference (no semantic model).",
            f"Match to MT: {round(score_mt, 4)}",
            f"Match to gloss: {round(score_gloss, 4)}" if ref else "No gloss.",
        ]
        if score >= 0.9:
            verdict = "excellent"
        elif score >= 0.7:
            verdict = "good"
        elif score >= 0.5:
            verdict = "fair"
        else:
            verdict = "poor"
        return {"score": round(score, 4), "verdict": verdict, "reasons": reasons}

    reasons = []
    parts = []

    # 1) Semantic: src_zh vs user_en (rescaled so unrelated pairs score low)
    emb_src = embedding_model.encode(src_zh, convert_to_tensor=True)
    emb_user = embedding_model.encode(user_en, convert_to_tensor=True)
    raw_src_user = _cos_sim(emb_src, emb_user)
    sim_src_user = _rescale_similarity(raw_src_user)
    parts.append(("semantic_src_user", sim_src_user, 0.5))
    reasons.append(f"Semantic similarity to source: {raw_src_user} (rescaled: {sim_src_user})")

    # 2) Reference: user_en vs mt_en (rescaled)
    emb_mt = embedding_model.encode(mt_en, convert_to_tensor=True)
    raw_user_mt = _cos_sim(emb_user, emb_mt)
    sim_user_mt = _rescale_similarity(raw_user_mt)
    parts.append(("semantic_user_mt", sim_user_mt, 0.3))
    reasons.append(f"Alignment with reference: {raw_user_mt} (rescaled: {sim_user_mt})")

    # 3) Length ratio
    len_ref = max(len(mt_en), 1)
    ratio = len(user_en) / len_ref
    if ratio < 0.3:
        len_score = 0.3
        reasons.append("Translation much too short.")
    elif ratio > 3.0:
        len_score = 0.3
        reasons.append("Translation much too long.")
    elif ratio < 0.5:
        len_score = 0.7
        reasons.append("Translation somewhat short.")
    elif ratio > 2.0:
        len_score = 0.7
        reasons.append("Translation somewhat long.")
    else:
        len_score = 1.0
        reasons.append("Length OK.")
    parts.append(("length", len_score, 0.1))

    # 4) Missing numbers
    src_nums = set(_numbers_in_text(src_zh))
    mt_nums = set(_numbers_in_text(mt_en))
    user_nums = set(_numbers_in_text(user_en)) | set(re.findall(r"\d+", user_en))
    important = src_nums | mt_nums
    missing = important - user_nums
    if important and missing:
        num_score = max(0.5, 1.0 - 0.2 * len(missing))
        reasons.append(f"Missing numbers or number-words: {sorted(missing)[:5]}")
    else:
        num_score = 1.0
        if important:
            reasons.append("Numbers present.")
    parts.append(("numbers", num_score, 0.1))

    # Combined score [0,1]
    total = sum(v * w for _, v, w in parts)
    weight = sum(w for _, _, w in parts)
    score = max(0.0, min(1.0, total / weight))

    if score >= 0.8:
        verdict = "excellent"
    elif score >= 0.6:
        verdict = "good"
    elif score >= 0.4:
        verdict = "fair"
    else:
        verdict = "poor"

    return {"score": round(score, 4), "verdict": verdict, "reasons": reasons}
