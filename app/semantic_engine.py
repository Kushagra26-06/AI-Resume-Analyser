import os
import re
import httpx
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _split_chunks(text: str, min_len: int = 20) -> list[str]:
    chunks = [c.strip() for c in re.split(r"[\n.!?]+", text) if len(c.strip()) >= min_len]
    return chunks if chunks else [text.strip()]


def compute_lsa_similarity(resume_text: str, jd_text: str) -> float:
    """Compute local Latent Semantic Analysis (TF-IDF + SVD) similarity (0-100)."""
    docs = _split_chunks(resume_text) + _split_chunks(jd_text)
    if len(docs) < 2:
        return 0.0

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf = vectorizer.fit_transform([resume_text, jd_text] + docs)
    n_components = min(50, tfidf.shape[0] - 1, tfidf.shape[1] - 1)
    if n_components < 2:
        sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])
        return round(max(0.0, min(100.0, sim * 100)), 1)

    svd = TruncatedSVD(n_components=n_components, random_state=42)
    reduced = svd.fit_transform(tfidf)
    sim = float(cosine_similarity(reduced[0:1], reduced[1:2])[0][0])
    return round(max(0.0, min(100.0, sim * 100)), 1)


async def compute_gemini_embedding_similarity(resume_text: str, jd_text: str, api_key: str) -> float | None:
    """Compute cosine similarity using Gemini text-embedding-004."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:batchEmbedContents?key={api_key}"
    payload = {
        "requests": [
            {"model": "models/text-embedding-004", "content": {"parts": [{"text": resume_text[:8000]}]}},
            {"model": "models/text-embedding-004", "content": {"parts": [{"text": jd_text[:8000]}]}},
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            emb1 = np.array(data["embeddings"][0]["values"], dtype=float)
            emb2 = np.array(data["embeddings"][1]["values"], dtype=float)
            denom = np.linalg.norm(emb1) * np.linalg.norm(emb2)
            if denom == 0:
                return 0.0
            sim = float(np.dot(emb1, emb2) / denom)
            return round(max(0.0, min(100.0, sim * 100)), 1)
    except Exception:
        return None


async def compute_semantic_similarity(resume_text: str, jd_text: str) -> dict:
    """Run Phase 4 semantic similarity (Gemini Embeddings if key is set, else local LSA)."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        gemini_score = await compute_gemini_embedding_similarity(resume_text, jd_text, api_key)
        if gemini_score is not None:
            return {"semantic_score": gemini_score, "engine": "gemini-embedding-004"}

    lsa_score = compute_lsa_similarity(resume_text, jd_text)
    return {"semantic_score": lsa_score, "engine": "local-lsa"}
