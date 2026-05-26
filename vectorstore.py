"""
ChromaDB vector store with sentence-transformers embeddings.
Products are embedded as rich text combining title, price, condition, source.
"""

import logging
from typing import Any, Dict, List, Optional

import chromadb

from config import CHROMA_DB_PATH, COLLECTION_NAME, EMBEDDING_MODEL
from models import Product

logger = logging.getLogger(__name__)


class ProductVectorStore:
    def __init__(self, db_path: str = CHROMA_DB_PATH, collection_name: str = COLLECTION_NAME):
        self._db_path = db_path
        self._collection_name = collection_name
        self._client = chromadb.PersistentClient(path=db_path)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._encoder = None  # lazy-loaded so startup is fast

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_encoder(self):
        if self._encoder is None:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading embedding model '{EMBEDDING_MODEL}' (downloads ~80MB on first run)...")
            self._encoder = SentenceTransformer(EMBEDDING_MODEL)
        return self._encoder

    def _embed(self, texts: List[str]) -> List[List[float]]:
        enc = self._get_encoder()
        return enc.encode(texts, show_progress_bar=False, batch_size=64).tolist()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_products(self, products: List[Product]) -> int:
        """Upsert products into the vector store. Returns number added."""
        if not products:
            return 0

        # Avoid re-embedding products already in the store
        existing_ids = set(self._collection.get(include=[])["ids"])
        new_products = [p for p in products if p.id not in existing_ids]

        if not new_products:
            logger.info("All products already present in the store.")
            return 0

        texts = [p.to_text() for p in new_products]
        ids = [p.id for p in new_products]
        metadatas = [p.to_dict() for p in new_products]

        logger.info(f"Embedding {len(new_products)} products...")
        embeddings = self._embed(texts)

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.info(f"Upserted {len(new_products)} products. Store size: {self.count()}")
        return len(new_products)

    def search(self, query: str, n_results: int = 20) -> List[Dict[str, Any]]:
        """Return top-n products most semantically similar to query."""
        total = self.count()
        if total == 0:
            return []

        query_embedding = self._embed([query])[0]
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, total),
            include=["documents", "metadatas", "distances"],
        )

        output = []
        for i in range(len(results["documents"][0])):
            output.append({
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
            })
        return output

    def count(self) -> int:
        return self._collection.count()

    def clear(self):
        """Delete and recreate the collection."""
        self._client.delete_collection(self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store cleared.")

    def stats(self) -> Dict[str, Any]:
        """Return a quick summary of the store contents."""
        if self.count() == 0:
            return {"total": 0}
        all_data = self._collection.get(include=["metadatas"])
        metas = all_data["metadatas"]
        prices = [m["price"] for m in metas if m.get("price")]
        sources = {}
        for m in metas:
            s = m.get("source", "Unknown")
            sources[s] = sources.get(s, 0) + 1
        return {
            "total": len(metas),
            "price_min": min(prices) if prices else 0,
            "price_max": max(prices) if prices else 0,
            "price_avg": round(sum(prices) / len(prices), 2) if prices else 0,
            "sources": sources,
        }
