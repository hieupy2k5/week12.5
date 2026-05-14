from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
VENDOR_DIR = ROOT_DIR / ".vendor"
if VENDOR_DIR.exists():
    sys.path.insert(0, str(VENDOR_DIR))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.catalog_db import CatalogDB
from src.config import CATALOG_DB_PATH, VECTOR_DB_PATH
from src.data_loader import load_products
from src.embeddings import HashEmbeddings
from src.search_service import ProductSearchService
from src.vector_db import SQLiteVectorDB


def build_indexes() -> None:
    products = load_products()
    embeddings = HashEmbeddings()
    vector_db = SQLiteVectorDB(VECTOR_DB_PATH, embeddings)
    catalog_db = CatalogDB(CATALOG_DB_PATH)
    vector_db.initialize(products)
    catalog_db.initialize(products)
    print("Built catalog.db and vector.db successfully.")


def run_search(question: str) -> None:
    _ensure_indexes()
    service = _create_service()
    response = service.answer(question)
    print(json.dumps(response.model_dump(), ensure_ascii=False, indent=2))


def run_demo() -> None:
    _ensure_indexes()
    demo_queries = [
        "Tôi cần laptop mỏng nhẹ, pin lâu để làm việc văn phòng và lập trình",
        "Điện thoại nào chụp ảnh tốt và pin lớn?",
        "Sản phẩm Apple nào có giá cao nhất?",
        "Có bao nhiêu laptop còn hàng với rating trên 4.5?",
        "Giá trung bình của từng danh mục là bao nhiêu?",
        "Tai nghe nào rẻ nhất?",
    ]
    service = _create_service()
    for index, question in enumerate(demo_queries, start=1):
        response = service.answer(question)
        print(f"===== Query {index} =====")
        print(f"Question: {question}")
        print(f"Chosen tool: {response.tool}")
        print(f"Reason: {response.route_reason}")
        print("Answer:")
        print(response.answer)
        print("Raw result:")
        print(json.dumps(response.raw_result, ensure_ascii=False, indent=2))
        print()


def _create_service() -> ProductSearchService:
    embeddings = HashEmbeddings()
    vector_db = SQLiteVectorDB(VECTOR_DB_PATH, embeddings)
    catalog_db = CatalogDB(CATALOG_DB_PATH)
    return ProductSearchService(vector_db=vector_db, catalog_db=catalog_db)


def _ensure_indexes() -> None:
    if not VECTOR_DB_PATH.exists() or not CATALOG_DB_PATH.exists():
        build_indexes()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Demo vector DB + semantic search + text2sql with LangChain routing."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("build", help="Build SQLite catalog and vector DB from product data.")

    search_parser = subparsers.add_parser("search", help="Route one question to a tool.")
    search_parser.add_argument("question", help="Natural-language product query.")

    subparsers.add_parser("demo", help="Run a fixed set of demo queries.")

    args = parser.parse_args()
    if args.command == "build":
        build_indexes()
    elif args.command == "search":
        run_search(args.question)
    elif args.command == "demo":
        run_demo()


if __name__ == "__main__":
    main()
