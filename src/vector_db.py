from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
from langchain_core.embeddings import Embeddings

from src.schemas import Product, SemanticSearchResult


class SQLiteVectorDB:
    """Simple SQLite-backed vector store with product payloads."""

    def __init__(self, db_path: Path, embeddings: Embeddings) -> None:
        self.db_path = db_path
        self.embeddings = embeddings

    def initialize(self, products: list[Product]) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        texts = [product.searchable_text() for product in products]
        vectors = self.embeddings.embed_documents(texts)
        with sqlite3.connect(self.db_path) as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS product_vectors (
                    product_id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    vector_json TEXT NOT NULL
                )
                """
            )
            cursor.execute("DELETE FROM product_vectors")
            cursor.executemany(
                """
                INSERT INTO product_vectors (product_id, content, payload_json, vector_json)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        product.id,
                        product.searchable_text(),
                        json.dumps(product.payload(), ensure_ascii=False),
                        json.dumps(vector),
                    )
                    for product, vector in zip(products, vectors, strict=True)
                ],
            )
            connection.commit()

    def similarity_search(self, query: str, k: int = 4) -> list[SemanticSearchResult]:
        query_vector = np.array(self.embeddings.embed_query(query), dtype=np.float32)
        with sqlite3.connect(self.db_path) as connection:
            cursor = connection.execute(
                "SELECT product_id, payload_json, vector_json FROM product_vectors"
            )
            rows = cursor.fetchall()

        scored_rows: list[SemanticSearchResult] = []
        for product_id, payload_json, vector_json in rows:
            stored_vector = np.array(json.loads(vector_json), dtype=np.float32)
            score = float(np.dot(query_vector, stored_vector))
            product = Product.model_validate(json.loads(payload_json))
            scored_rows.append(
                SemanticSearchResult(product_id=product_id, score=score, product=product)
            )

        scored_rows.sort(key=lambda item: item.score, reverse=True)
        return scored_rows[:k]
