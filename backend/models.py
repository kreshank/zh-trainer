"""
Model loading and caching for translation and embeddings.
"""
import torch
from transformers import MarianMTModel, MarianTokenizer
from sentence_transformers import SentenceTransformer
from typing import Optional

_mt_model: Optional[MarianMTModel] = None
_mt_tokenizer: Optional[MarianTokenizer] = None
_embedding_model: Optional[SentenceTransformer] = None


def load_mt_model():
    """Load Chinese-to-English translation model (Helsinki-NLP/opus-mt-zh-en)."""
    global _mt_model, _mt_tokenizer
    if _mt_model is None or _mt_tokenizer is None:
        name = "Helsinki-NLP/opus-mt-zh-en"
        _mt_tokenizer = MarianTokenizer.from_pretrained(name)
        _mt_model = MarianMTModel.from_pretrained(name)
        _mt_model.eval()
    return _mt_model, _mt_tokenizer


def load_embedding_model():
    """Load multilingual embedding model (intfloat/multilingual-e5-small)."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer("intfloat/multilingual-e5-small")
    return _embedding_model


def translate_zh_to_en(text: str) -> str:
    """Translate Chinese text to English."""
    model, tokenizer = load_mt_model()
    inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True)
    with torch.no_grad():
        out = model.generate(**inputs)
    return tokenizer.decode(out[0], skip_special_tokens=True)


def embed_text(text: str) -> torch.Tensor:
    """Get embedding for text."""
    model = load_embedding_model()
    return model.encode(text, convert_to_tensor=True)
