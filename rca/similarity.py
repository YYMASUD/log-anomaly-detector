"""Similarity search over resolved incident text."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def similar_incidents(query: str, incidents: list[str], limit: int = 3) -> list[tuple[str, float]]:
    """Return the most similar prior incidents using TF-IDF cosine similarity."""
    if not incidents:
        return []
    matrix = TfidfVectorizer().fit_transform([query, *incidents])
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    return sorted(zip(incidents, scores.tolist()), key=lambda item: item[1], reverse=True)[:limit]

