from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from src.catalog_db import CatalogDB
from src.config import DEFAULT_TOP_K
from src.llm_support import (
    build_chat_model,
    build_router_chain,
    build_sql_planner_chain,
    build_summary_chain,
)
from src.schemas import QueryResponse
from src.vector_db import SQLiteVectorDB


class ProductSearchService:
    def __init__(self, vector_db: SQLiteVectorDB, catalog_db: CatalogDB) -> None:
        self.vector_db = vector_db
        self.catalog_db = catalog_db
        self.llm = build_chat_model()
        self.router_chain = build_router_chain(self.llm)
        self.sql_planner_chain = build_sql_planner_chain(self.llm)
        self.summary_chain = build_summary_chain(self.llm)

        @tool
        def semantic_search(question: str) -> list[dict[str, Any]]:
            """Tìm sản phẩm theo độ tương đồng ngữ nghĩa."""
            results = self.vector_db.similarity_search(question, k=DEFAULT_TOP_K)
            reranked = self._rerank_semantic_results(question, results)
            return [
                {
                    "id": item.product.id,
                    "name": item.product.name,
                    "brand": item.product.brand,
                    "category": item.product.category,
                    "price": item.product.price,
                    "rating": item.product.rating,
                    "tags": item.product.tags,
                    "score": item.score,
                    "description": item.product.description,
                }
                for item in reranked
            ]

        @tool
        def text2sql(question: str) -> dict[str, Any]:
            """Sinh SQL từ ngôn ngữ tự nhiên và truy vấn catalog sản phẩm."""
            plan = self.sql_planner_chain.invoke({"question": question})
            rows = self.catalog_db.execute(plan.sql)
            return {"sql": plan.sql, "explanation": plan.explanation, "rows": rows}

        self.semantic_tool = semantic_search
        self.sql_tool = text2sql
        self.tool_map = {
            "semantic_search": semantic_search,
            "text2sql": text2sql,
        }

    def answer(self, question: str) -> QueryResponse:
        decision = self.router_chain.invoke({"question": question})
        tool = self.tool_map[decision.tool]
        raw_result = tool.invoke({"question": question})
        answer = self.summary_chain.invoke(
            {
                "question": question,
                "tool": decision.tool,
                "result": raw_result,
            }
        )
        return QueryResponse(
            question=question,
            tool=decision.tool,
            route_reason=decision.reason,
            raw_result=raw_result,
            answer=answer,
        )

    def _rerank_semantic_results(self, question: str, results: list[Any]) -> list[Any]:
        question_lower = question.lower()
        category_aliases = {
            "laptop": ["laptop", "notebook"],
            "phone": ["điện thoại", "smartphone", "phone"],
            "headphone": ["tai nghe", "headphone", "earbud"],
            "tablet": ["tablet", "máy tính bảng", "ipad"],
            "ereader": ["máy đọc sách", "đọc sách", "kindle"],
            "home_appliance": ["máy hút bụi", "gia dụng", "gia đình"],
        }
        for item in results:
            if any(alias in question_lower for alias in category_aliases.get(item.product.category, [])):
                item.score += 0.2
            if item.product.brand.lower() in question_lower:
                item.score += 0.1

        results.sort(key=lambda item: item.score, reverse=True)
        return results
