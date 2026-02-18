from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import models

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
