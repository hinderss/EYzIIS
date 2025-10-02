from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


def diversity_score(documents):
    if not documents:
        return 0.0

    texts = [(doc.title + " " + doc.content + " " + ", ".join(doc.keywords)) for doc in documents]

    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(texts)

    similarity_matrix = cosine_similarity(tfidf_matrix)

    n = len(documents)
    if n == 1:
        return 1.0

    upper_tri_indices = np.triu_indices(n, k=1)
    mean_similarity = np.mean(similarity_matrix[upper_tri_indices])

    diversity = 1 - mean_similarity
    return diversity
