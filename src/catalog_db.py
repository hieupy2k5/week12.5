from __future__ import annotations

import sqlite3
from pathlib import Path

from src.schemas import Product


class CatalogDB:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self, products: list[Product]) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    price INTEGER NOT NULL,
                    stock INTEGER NOT NULL,
                    rating REAL NOT NULL,
                    tags TEXT NOT NULL,
                    description TEXT NOT NULL
                )
                """
            )
            cursor.execute("DELETE FROM products")
            cursor.executemany(
                """
                INSERT INTO products (id, name, category, brand, price, stock, rating, tags, description)
                VALUES (:id, :name, :category, :brand, :price, :stock, :rating, :tags, :description)
                """,
                [
                    {
                        "id": product.id,
                        "name": product.name,
                        "category": product.category,
                        "brand": product.brand,
                        "price": product.price,
                        "stock": product.stock,
                        "rating": product.rating,
                        "tags": ", ".join(product.tags),
                        "description": product.description,
                    }
                    for product in products
                ],
            )
            connection.commit()

    def execute(self, sql: str) -> list[dict[str, object]]:
        with sqlite3.connect(self.db_path) as connection:
            connection.row_factory = sqlite3.Row
            cursor = connection.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
