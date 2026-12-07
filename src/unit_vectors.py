"""Small helpers for cosine similarity with sparse TF-IDF vectors (steps 5b and 5d)."""

import numpy as np
from scipy import sparse


def unit_centroid(tfidf_rows):
    """Mean TF-IDF vector of a set of documents, scaled to length 1."""
    centroid = np.asarray(tfidf_rows.mean(axis=0)).ravel()
    return centroid / np.linalg.norm(centroid)


def unit_rows(matrix):
    """Scale every row of a sparse matrix to length 1 (rows of zeros stay zero), so the
    dot product with a unit vector is the cosine similarity."""
    norms = np.sqrt(np.asarray(matrix.multiply(matrix).sum(axis=1)).ravel())
    scale = np.where(norms > 0, 1.0 / np.where(norms > 0, norms, 1.0), 0.0)
    return sparse.diags(scale) @ matrix
