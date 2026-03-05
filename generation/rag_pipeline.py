"""
Project Prism — RAG Pipeline

ChromaDB vector store for indexing consumer reviews and retrieving
relevant context for concept generation.
"""

import logging
from pathlib import Path
from typing import List, Optional

from config.settings import settings
from models import ReviewData

logger = logging.getLogger("Project Prism.generation.rag_pipeline")


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline using ChromaDB.

    Indexes consumer reviews and provides retrieval for concept generation.
    """

    def __init__(self):
        self._client = None
        self._collection = None
        self._embedding_fn = None

    def _get_client(self):
        """Initialize ChromaDB persistent client."""
        if self._client is None:
            import chromadb

            persist_dir = Path(settings.chroma.persist_dir)
            persist_dir.mkdir(parents=True, exist_ok=True)

            self._client = chromadb.PersistentClient(
                path=str(persist_dir)
            )
        return self._client

    def _get_collection(self):
        """Get or create the reviews collection."""
        if self._collection is None:
            client = self._get_client()
            self._collection = client.get_or_create_collection(
                name=settings.chroma.collection_name,
                metadata={"description": "Project Prism consumer reviews"},
            )
        return self._collection

    def index_reviews(self, reviews: List[ReviewData]) -> int:
        """
        Index reviews into ChromaDB.

        Args:
            reviews: Reviews to index.

        Returns:
            Number of reviews indexed.
        """
        collection = self._get_collection()

        documents = []
        metadatas = []
        ids = []

        for i, review in enumerate(reviews):
            doc_id = f"{review.source.value}_{i}_{hash(review.review_text) % 10000}"
            documents.append(review.review_text)
            metadatas.append({
                "source": review.source.value,
                "category": review.category,
                "product_name": review.product_name or "",
                "rating": str(review.rating) if review.rating else "",
            })
            ids.append(doc_id)

        # Batch upsert (ChromaDB handles embeddings internally)
        batch_size = 100
        indexed = 0
        for start in range(0, len(documents), batch_size):
            end = min(start + batch_size, len(documents))
            collection.upsert(
                documents=documents[start:end],
                metadatas=metadatas[start:end],
                ids=ids[start:end],
            )
            indexed += end - start

        logger.info(f"Indexed {indexed} reviews into ChromaDB")
        return indexed

    def retrieve(
        self,
        query: str,
        n_results: int = 10,
        category: Optional[str] = None,
    ) -> List[dict]:
        """
        Retrieve relevant reviews for a query.

        Args:
            query: Search query (e.g., a complaint topic).
            n_results: Number of results to return.
            category: Optional category filter.

        Returns:
            List of dicts with 'document', 'metadata', 'distance'.
        """
        collection = self._get_collection()

        where = None
        if category:
            where = {"category": category}

        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where,
        )

        formatted = []
        if results and results["documents"]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                formatted.append({
                    "document": doc,
                    "metadata": meta,
                    "distance": dist,
                })

        logger.debug(f"Retrieved {len(formatted)} results for query: '{query[:50]}...'")
        return formatted

    def get_consumer_evidence(
        self,
        topic: str,
        category: str,
        n_quotes: int = 5,
    ) -> List[str]:
        """
        Get consumer quotes as evidence for concept generation.

        Returns actual consumer text that can be cited in the product brief.
        """
        results = self.retrieve(topic, n_results=n_quotes, category=category)
        quotes = []
        for r in results:
            doc = r["document"]
            source = r["metadata"].get("source", "unknown")
            quotes.append(f'"{doc[:200]}" — {source}')
        return quotes
