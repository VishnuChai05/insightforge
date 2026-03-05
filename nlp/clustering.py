"""
Project Prism — Embedding-Based Clustering

Clusters review texts using sentence embeddings + HDBSCAN/KMeans.
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
from models import ReviewData

logger = logging.getLogger("Project Prism.nlp.clustering")


class EmbeddingClusterer:
    """
    Clusters reviews by semantic similarity using sentence embeddings.
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        method: str = "hdbscan",
        min_cluster_size: int = 5,
    ):
        self.model_name = model_name
        self.method = method
        self.min_cluster_size = min_cluster_size
        self._model = None

    def _get_embedding_model(self):
        """Lazy-load the sentence transformer model."""
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for a list of texts."""
        model = self._get_embedding_model()
        embeddings = model.encode(texts, show_progress_bar=False, batch_size=32)
        return np.array(embeddings)

    def cluster(
        self, embeddings: np.ndarray
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Cluster embeddings using HDBSCAN or KMeans.

        Returns:
            Tuple of (labels, probabilities or None).
        """
        if self.method == "hdbscan":
            from sklearn.cluster import HDBSCAN

            clusterer = HDBSCAN(
                min_cluster_size=self.min_cluster_size,
                min_samples=2,
            )
            labels = clusterer.fit_predict(embeddings)
            probs = clusterer.probabilities_
            return labels, probs
        else:
            from sklearn.cluster import KMeans

            n_clusters = max(2, len(embeddings) // self.min_cluster_size)
            n_clusters = min(n_clusters, 20)
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = kmeans.fit_predict(embeddings)
            return labels, None

    def fit_transform(
        self, reviews: List[ReviewData]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Embed and cluster reviews. Returns (labels, embeddings)."""
        texts = [r.review_text for r in reviews]
        if len(texts) < self.min_cluster_size:
            logger.warning(f"Too few texts ({len(texts)}) for clustering")
            return np.zeros(len(texts), dtype=int), self.embed(texts)

        embeddings = self.embed(texts)

        # Reduce dimensionality for clustering
        from umap import UMAP

        reducer = UMAP(
            n_components=min(10, len(texts) - 1),
            random_state=42,
            metric="cosine",
        )
        reduced = reducer.fit_transform(embeddings)

        labels, _ = self.cluster(reduced)

        n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        logger.info(f"Clustering: found {n_clusters} clusters from {len(texts)} reviews")

        return labels, embeddings

    def get_cluster_texts(
        self, reviews: List[ReviewData], labels: np.ndarray
    ) -> Dict[int, List[str]]:
        """Group review texts by cluster label."""
        clusters: Dict[int, List[str]] = {}
        for review, label in zip(reviews, labels):
            label = int(label)
            if label == -1:
                continue
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(review.review_text)
        return clusters
