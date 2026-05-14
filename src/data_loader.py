from __future__ import annotations

import json

from src.config import PRODUCTS_PATH
from src.schemas import Product


def load_products() -> list[Product]:
    data = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    return [Product.model_validate(item) for item in data]
