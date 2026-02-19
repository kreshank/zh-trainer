from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import models, storage, srs, scoring


class ScoreBody(BaseModel):
    phrase_id: str
    user_translation: str


class GradeBody(BaseModel):
    phrase_id: str
    user_translation: str
    grade: str  # again | hard | good | easy

app = FastAPI(title="ZhTrainer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Load models on startup."""
    models.load_mt_model()
    models.load_embedding_model()


@app.get("/")
def root():
    return {"message": "ZhTrainer backend"}


@app.get("/test-models")
def test_models():
    """Verify MT and embedding models are loaded and respond."""
    try:
        mt_model, mt_tok = models.load_mt_model()
        emb_model = models.load_embedding_model()
        test_zh = "你好"
        trans = models.translate_zh_to_en(test_zh)
        emb = models.embed_text(test_zh)
        return {
            "status": "ok",
            "mt_loaded": mt_model is not None,
            "embedding_loaded": emb_model is not None,
            "test_translation": {"in": test_zh, "out": trans},
            "embedding_shape": list(emb.shape),
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


@app.get("/test-srs")
def test_srs():
    """Verify SRS: next phrase selection and optional grade simulation."""
    phrases = storage.load_phrases()
    srs_data = storage.load_srs()
    next_p = srs.get_next_phrase(phrases, srs_data)
    sample = dict(list(srs_data.items())[:3])
    return {
        "next_phrase": next_p,
        "srs_entry_count": len(srs_data),
        "srs_sample": sample,
    }


@app.post("/test-srs/grade")
def test_srs_grade(
    phrase_id: str = Query(...),
    grade: str = Query(...),
):
    """Apply a grade and save; return updated next phrase (for Step 3 verification)."""
    phrases = storage.load_phrases()
    srs_data = storage.load_srs()
    srs.update_card(srs_data, phrase_id, grade.lower())
    storage.save_srs(srs_data)
    next_p = srs.get_next_phrase(phrases, srs_data)
    return {
        "graded": phrase_id,
        "grade": grade,
        "next_phrase": next_p,
        "updated_srs_entry": srs_data.get(phrase_id),
    }


@app.get("/next")
def get_next():
    """Return the next phrase to practice (SRS due)."""
    phrases = storage.load_phrases()
    srs_data = storage.load_srs()
    if not phrases:
        raise HTTPException(status_code=404, detail="No phrases available")
    next_p = srs.get_next_phrase(phrases, srs_data)
    if next_p is None:
        next_p = phrases[0]
    return {
        "id": next_p["id"],
        "zh": next_p["zh"],
        "pinyin": next_p["pinyin"],
        "en_gloss": next_p["en_gloss"],
    }


@app.post("/score")
def score(body: ScoreBody):
    """Score the translation only (no SRS update). Returns feedback for display."""
    phrases = storage.load_phrases()
    phrase = next((p for p in phrases if p["id"] == body.phrase_id), None)
    if phrase is None:
        raise HTTPException(404, detail="Phrase not found")
    mt_en = models.translate_zh_to_en(phrase["zh"])
    emb = models.load_embedding_model()
    en_gloss = phrase.get("en_gloss") if len(phrase.get("zh", "").strip()) <= 6 else None
    result = scoring.score_translation(
        phrase["zh"], body.user_translation, mt_en, emb, en_gloss=en_gloss
    )
    return {
        "score": result["score"],
        "verdict": result["verdict"],
        "reasons": result["reasons"],
        "model_translation": mt_en,
    }


@app.post("/grade")
def grade(body: GradeBody):
    """Update SRS with grade (call after user has seen feedback from POST /score)."""
    valid = ("again", "hard", "good", "easy")
    if body.grade.lower() not in valid:
        raise HTTPException(400, detail=f"grade must be one of: {valid}")
    phrases = storage.load_phrases()
    srs_data = storage.load_srs()
    if not any(p["id"] == body.phrase_id for p in phrases):
        raise HTTPException(404, detail="Phrase not found")
    srs.update_card(srs_data, body.phrase_id, body.grade.lower())
    storage.save_srs(srs_data)
    return {"status": "ok"}


@app.get("/stats")
def stats():
    """Return review statistics."""
    phrases = storage.load_phrases()
    srs_data = storage.load_srs()
    total = len(phrases)
    reviewed = len(srs_data)
    grade_counts = {"again": 0, "hard": 0, "good": 0, "easy": 0}
    total_reviews = 0
    for card in srs_data.values():
        for h in card.get("history", []):
            g = h.get("grade", "").lower()
            if g in grade_counts:
                grade_counts[g] += 1
                total_reviews += 1
    return {
        "total_phrases": total,
        "reviewed_phrases": reviewed,
        "new_phrases": total - reviewed,
        "total_reviews": total_reviews,
        "reviews_by_grade": grade_counts,
    }


@app.get("/test-score")
def test_score(
    src_zh: str = Query("你好"),
    user_en: str = Query("hello"),
    en_gloss: Optional[str] = Query(None),
):
    """Score a translation. For short src_zh (≤6 chars), pass en_gloss to use reference-based scoring."""
    mt_en = models.translate_zh_to_en(src_zh)
    emb = models.load_embedding_model()
    result = scoring.score_translation(src_zh, user_en, mt_en, emb, en_gloss=en_gloss)
    return {"model_translation": mt_en, "short_phrase": len(src_zh.strip()) <= 6, **result}
