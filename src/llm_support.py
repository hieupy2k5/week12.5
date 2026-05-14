from __future__ import annotations

import os
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from src.schemas import RouteDecision, SQLPlan


def build_chat_model() -> ChatOpenAI | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    model_name = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    return ChatOpenAI(model=model_name, temperature=0)


def build_router_chain(llm: ChatOpenAI | None):
    if llm is None:
        return RunnableLambda(_heuristic_route)

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "Bạn là bộ định tuyến công cụ cho hệ thống tìm kiếm sản phẩm.\n"
                    "Chọn `semantic_search` khi người dùng mô tả nhu cầu, cảm nhận, use case,"
                    " hoặc mong muốn mơ hồ như pin lâu, camera tốt, mỏng nhẹ.\n"
                    "Chọn `text2sql` khi câu hỏi cần tổng hợp, đếm, lọc theo giá, rating, stock,"
                    " cao nhất, thấp nhất, trung bình, hoặc so sánh dữ liệu có cấu trúc."
                ),
            ),
            ("human", "Câu hỏi: {question}"),
        ]
    )
    return prompt | llm.with_structured_output(RouteDecision)


def build_sql_planner_chain(llm: ChatOpenAI | None):
    if llm is None:
        return RunnableLambda(_heuristic_sql_plan)

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "Bạn chuyển câu hỏi tiếng Việt thành SQL SQLite trên bảng `products` với schema:\n"
                    "products(id, name, category, brand, price, stock, rating, tags, description)\n"
                    "Chỉ trả về JSON khớp schema gồm `sql` và `explanation`.\n"
                    "Nếu có thể, dùng LIMIT 5 cho các truy vấn liệt kê."
                ),
            ),
            ("human", "Câu hỏi: {question}"),
        ]
    )
    return prompt | llm.with_structured_output(SQLPlan)


def build_summary_chain(llm: ChatOpenAI | None):
    if llm is None:
        return RunnableLambda(_fallback_summary)

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "Bạn là trợ lý bán hàng. Hãy tóm tắt kết quả tìm kiếm sản phẩm một cách ngắn gọn,"
                    " nêu các lựa chọn phù hợp nhất và lý do."
                ),
            ),
            (
                "human",
                "Câu hỏi: {question}\n"
                "Công cụ đã dùng: {tool}\n"
                "Kết quả thô:\n{result}\n"
                "Hãy trả lời bằng tiếng Việt.",
            ),
        ]
    )
    return prompt | llm | RunnableLambda(lambda message: message.content)


def _heuristic_route(payload: dict[str, Any]) -> RouteDecision:
    question = payload["question"].lower()
    sql_keywords = [
        "bao nhiêu",
        "trung bình",
        "cao nhất",
        "thấp nhất",
        "đắt nhất",
        "rẻ nhất",
        "tồn kho",
        "stock",
        "rating",
        "giá",
        "đếm",
        "count",
        "trên",
        "dưới",
        "lớn hơn",
        "nhỏ hơn",
        "theo danh mục",
    ]
    if any(keyword in question for keyword in sql_keywords):
        return RouteDecision(
            tool="text2sql",
            reason="Câu hỏi có dấu hiệu tổng hợp hoặc lọc dữ liệu có cấu trúc nên phù hợp với SQL.",
        )
    return RouteDecision(
        tool="semantic_search",
        reason="Câu hỏi thiên về nhu cầu sử dụng và mức độ phù hợp ngữ nghĩa.",
    )


def _heuristic_sql_plan(payload: dict[str, Any]) -> SQLPlan:
    question = payload["question"].lower()

    if "trung bình" in question and "danh mục" in question:
        return SQLPlan(
            sql="SELECT category, ROUND(AVG(price), 0) AS avg_price FROM products GROUP BY category ORDER BY avg_price DESC;",
            explanation="Tính giá trung bình theo từng danh mục.",
        )

    if "bao nhiêu" in question and "laptop" in question and "rating" in question:
        return SQLPlan(
            sql="SELECT COUNT(*) AS total FROM products WHERE category = 'laptop' AND stock > 0 AND rating > 4.5;",
            explanation="Đếm số laptop còn hàng và có rating lớn hơn 4.5.",
        )

    if "rẻ nhất" in question and "tai nghe" in question:
        return SQLPlan(
            sql="SELECT id, name, brand, price, rating FROM products WHERE category = 'headphone' ORDER BY price ASC LIMIT 5;",
            explanation="Lấy các tai nghe có giá thấp nhất.",
        )

    if ("đắt nhất" in question or "cao nhất" in question) and "apple" in question and (
        "giá" in question or "price" in question
    ):
        return SQLPlan(
            sql="SELECT id, name, category, brand, price, rating FROM products WHERE brand = 'Apple' ORDER BY price DESC LIMIT 5;",
            explanation="Tìm sản phẩm Apple có giá cao nhất.",
        )

    if "pin" in question or "camera" in question or "mỏng nhẹ" in question:
        return SQLPlan(
            sql="SELECT id, name, category, brand, price, rating FROM products ORDER BY rating DESC LIMIT 5;",
            explanation="Không đủ cấu trúc để text2sql chính xác, dùng truy vấn mặc định các sản phẩm rating cao.",
        )

    return SQLPlan(
        sql=(
            "SELECT id, name, category, brand, price, stock, rating "
            "FROM products ORDER BY rating DESC, price DESC LIMIT 5;"
        ),
        explanation="Fallback cho các câu hỏi có thể trả lời bằng dữ liệu có cấu trúc.",
    )


def _fallback_summary(payload: dict[str, Any]) -> str:
    tool = payload["tool"]
    result = payload["result"]
    question = payload["question"]
    if tool == "semantic_search":
        lines = [f"Truy vấn: {question}", "Top sản phẩm phù hợp:"]
        for item in result:
            lines.append(
                f"- {item['name']} ({item['brand']}, {item['category']}) | score={item['score']:.3f} | "
                f"giá={item['price']:,} VND | tags={', '.join(item['tags'])}"
            )
        return "\n".join(lines)

    lines = [f"Truy vấn: {question}", "Kết quả dữ liệu có cấu trúc:"]
    for row in result["rows"]:
        lines.append(f"- {row}")
    lines.append(f"SQL: {result['sql']}")
    return "\n".join(lines)
