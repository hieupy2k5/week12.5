from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str
    name: str
    category: str
    brand: str
    price: int
    stock: int
    rating: float
    tags: list[str] = Field(default_factory=list)
    description: str

    def searchable_text(self) -> str:
        return " | ".join(
            [
                self.name,
                self.category,
                self.brand,
                " ".join(self.tags),
                self.description,
            ]
        )

    def payload(self) -> dict[str, Any]:
        return self.model_dump()


class SemanticSearchResult(BaseModel):
    product_id: str
    score: float
    product: Product


class RouteDecision(BaseModel):
    tool: Literal["semantic_search", "text2sql"]
    reason: str


class SQLPlan(BaseModel):
    sql: str
    explanation: str


class QueryResponse(BaseModel):
    question: str
    tool: str
    route_reason: str
    raw_result: Any
    answer: str
