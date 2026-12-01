
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.nlp import normalize_bilingual_text
from app.cache import similarity_cache
from app.models import Complaint


def _get_cached_corpus(complaints: list[Complaint]) -> tuple[list[Complaint], TfidfVectorizer, object]:
    """Build or reuse cached TF-IDF vectorizer & document matrix for the current complaint corpus."""
    latest_updated = max((c.updated_at.isoformat() for c in complaints if c.updated_at), default="empty")
    id_checksum = sum(c.id or 0 for c in complaints)
    cache_key = f"tfidf_corpus:{len(complaints)}:{id_checksum}:{latest_updated}"

    def _build():
        corpus_texts = [normalize_bilingual_text(f"{c.title} {c.description}") for c in complaints]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        doc_vectors = vectorizer.fit_transform(corpus_texts)
        return complaints, vectorizer, doc_vectors

    return similarity_cache.get_or_set(cache_key, _build)


def find_similar_complaints(
    query_text: str,
    complaints: list[Complaint],
    district: str | None = None,
    threshold: float = 0.45,
    top_k: int = 5,
    exclude_code: str | None = None,
) -> tuple[bool, list[dict]]:
    """Find semantically similar / potentially duplicate complaints using cached bilingual TF-IDF cosine similarity."""
    if not complaints:
        return False, []

    cached_complaints, vectorizer, doc_vectors = _get_cached_corpus(complaints)
    query_norm = normalize_bilingual_text(query_text)
    query_vector = vectorizer.transform([query_norm])

    sims = cosine_similarity(query_vector, doc_vectors)[0]
    scored = []
    for idx, sim in enumerate(sims):
        comp = cached_complaints[idx]
        if exclude_code and comp.complaint_code == exclude_code:
            continue
        adjusted_sim = float(sim)
        # Mild regional boost if same district matches recurring local complaint
        if district and comp.district.lower() == district.lower() and adjusted_sim >= 0.2:
            adjusted_sim = min(0.99, adjusted_sim + 0.08)
        scored.append((adjusted_sim, comp))

    scored.sort(key=lambda item: item[0], reverse=True)
    matches = []
    for sim_val, comp in scored[:top_k]:
        if sim_val >= max(0.18, threshold * 0.55):
            matches.append(
                {
                    "complaint_code": comp.complaint_code,
                    "title": comp.title,
                    "district": comp.district,
                    "department": comp.department,
                    "category": comp.category,
                    "status": comp.status,
                    "similarity": round(sim_val, 2),
                    "submitted_at": comp.submitted_at,
                }
            )

    is_duplicate = any(m["similarity"] >= threshold for m in matches)
    return is_duplicate, matches
