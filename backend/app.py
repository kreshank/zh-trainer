from typing import Optional
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from backend import models, storage, srs, scoring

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
