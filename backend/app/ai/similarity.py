from typing import Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.nlp import normalize_bilingual_text
from app.models import Complaint


def find_similar_complaints(
    query_text: str,
    complaints: list[Complaint],
    district: Optional[str] = None,
    threshold: float = 0.45,
    top_k: int = 5,
    exclude_code: Optional[str] = None,
) -> tuple[bool, list[dict]]:
    """Find semantically similar / potentially duplicate complaints using bilingual TF-IDF cosine similarity."""
    candidates = [c for c in complaints if c.complaint_code != exclude_code]
    if not candidates:
        return False, []

    corpus_texts = [normalize_bilingual_text(f"{c.title} {c.description}") for c in candidates]
    query_norm = normalize_bilingual_text(query_text)

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    matrix = vectorizer.fit_transform(corpus_texts + [query_norm])
    doc_vectors = matrix[:-1]
    query_vector = matrix[-1]

    sims = cosine_similarity(query_vector, doc_vectors)[0]
    scored = []
    for idx, sim in enumerate(sims):
        comp = candidates[idx]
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
