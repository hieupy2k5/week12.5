from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PRODUCTS_PATH = DATA_DIR / "products.json"
CATALOG_DB_PATH = DATA_DIR / "catalog.db"
VECTOR_DB_PATH = DATA_DIR / "vector.db"
DEFAULT_TOP_K = 4
EMBEDDING_DIM = 256
