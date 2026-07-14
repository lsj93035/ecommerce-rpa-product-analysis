"""Small, safe query API for the Dify AI问数 workflow."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "ecommerce.db"

ALLOWED_FIELDS = {
    "platform",
    "keyword",
    "product_name",
    "price_numeric",
    "price_band",
    "shop_name",
    "comment_count_numeric",
    "shop_type",
    "hit_keywords",
    "rank_score",
    "product_url",
    "promotion",
    "collect_time",
}
NUMERIC_FIELDS = {"price_numeric", "comment_count_numeric", "rank_score"}
OPERATIONS = {"filter", "top_n", "aggregate", "compare", "keyword_frequency", "price_band"}


class QueryRequest(BaseModel):
    operation: Literal[
        "filter", "top_n", "aggregate", "compare", "keyword_frequency", "price_band"
    ]
    conditions: dict[str, Any] = Field(default_factory=dict)
    sort_by: str | None = None
    sort_order: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=10, ge=1, le=100)
    field: str | None = None
    # Dify may serialize an unused planner field as null. Treat that as the
    # default count metric instead of rejecting an otherwise valid query.
    metric: Literal["count", "avg", "min", "max"] | None = "count"
    group_by: str | None = None
    items: list[str] = Field(default_factory=list)


class QueryResponse(BaseModel):
    answer: str
    rows: list[dict[str, Any]] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    warning: str = ""


app = FastAPI(title="E-commerce AI Query API", version="0.1.0")


def _connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail="数据库不存在，请先运行 import_excel.py")
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _rows() -> list[dict[str, Any]]:
    connection = _connection()
    try:
        return [dict(row) for row in connection.execute("SELECT * FROM products")]
    finally:
        connection.close()


def _validate_field(field: str | None) -> str:
    if not field or field not in ALLOWED_FIELDS:
        raise ValueError(f"不支持的字段：{field}")
    return field


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _matches(value: Any, condition: Any) -> bool:
    if isinstance(condition, dict):
        for operator, expected in condition.items():
            if operator == "contains":
                if str(expected).lower() not in str(value or "").lower():
                    return False
                continue
            if operator == "in":
                if value not in expected:
                    return False
                continue

            actual = _number(value) if isinstance(expected, (int, float)) else value
            target = _number(expected) if isinstance(expected, (int, float)) else expected
            if operator == "eq" and actual != target:
                return False
            if operator == "lt" and (actual is None or actual >= target):
                return False
            if operator == "lte" and (actual is None or actual > target):
                return False
            if operator == "gt" and (actual is None or actual <= target):
                return False
            if operator == "gte" and (actual is None or actual < target):
                return False
        return True
    return value == condition


def _filter(rows: list[dict[str, Any]], conditions: dict[str, Any]) -> list[dict[str, Any]]:
    for field in conditions:
        _validate_field(field)
    return [
        row for row in rows if all(_matches(row.get(field), condition) for field, condition in conditions.items())
    ]


def _sort(rows: list[dict[str, Any]], field: str | None, order: str) -> list[dict[str, Any]]:
    if not field:
        return rows
    _validate_field(field)
    reverse = order == "desc"
    return sorted(
        rows,
        key=lambda row: (_number(row.get(field)) if field in NUMERIC_FIELDS else str(row.get(field) or "")),
        reverse=reverse,
    )


def _evidence(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    keys = [
        "product_name",
        "price_numeric",
        "comment_count_numeric",
        "shop_name",
        "shop_type",
        "rank_score",
        "product_url",
    ]
    return [{key: row.get(key) for key in keys} for row in rows[:10]]


def _aggregate(rows: list[dict[str, Any]], request: QueryRequest) -> QueryResponse:
    field = _validate_field(request.field) if request.metric != "count" else request.field
    if request.metric != "count" and field not in NUMERIC_FIELDS:
        raise ValueError("avg、min、max只能用于数值字段")

    if request.group_by:
        group_by = _validate_field(request.group_by)
        grouped: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            grouped.setdefault(str(row.get(group_by) or "未知"), []).append(row)
        result = {}
        for name, group in grouped.items():
            values = [_number(row.get(field)) for row in group] if field else []
            values = [value for value in values if value is not None]
            result[name] = len(group) if request.metric == "count" else _calculate(request.metric, values)
        return QueryResponse(
            answer=f"已按{group_by}完成{request.metric}统计",
            metrics={"metric": request.metric, "field": field, "group_by": group_by, "result": result},
            evidence=_evidence(rows),
        )

    values = [_number(row.get(field)) for row in rows] if field else []
    values = [value for value in values if value is not None]
    result = len(rows) if request.metric == "count" else _calculate(request.metric, values)
    return QueryResponse(
        answer=f"{request.metric}统计结果为：{result}",
        metrics={"metric": request.metric, "field": field, "result": result},
        evidence=_evidence(rows),
    )


def _calculate(metric: str, values: list[float]) -> float | None:
    if not values:
        return None
    if metric == "avg":
        return round(sum(values) / len(values), 2)
    if metric == "min":
        return min(values)
    if metric == "max":
        return max(values)
    return len(values)


@app.get("/health")
def health() -> dict[str, Any]:
    rows = _rows()
    return {"status": "ok", "database": str(DB_PATH), "product_count": len(rows)}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest | list[QueryRequest]) -> QueryResponse:
    # Some LLM planners wrap a single query object in a one-item JSON array.
    # Accept that harmless shape so the Dify workflow remains robust while the
    # API still executes exactly one whitelisted operation per request.
    if isinstance(request, list):
        if len(request) != 1:
            raise HTTPException(
                status_code=400,
                detail="请求必须是一个查询对象，或只包含一个查询对象的数组",
            )
        request = request[0]

    if request.metric is None:
        request.metric = "count"

    try:
        rows = _filter(_rows(), request.conditions)

        if request.operation == "filter":
            rows = _sort(rows, request.sort_by, request.sort_order)[: request.limit]
            return QueryResponse(
                answer=f"找到{len(rows)}条符合条件的商品",
                rows=rows,
                metrics={"matched_count": len(rows)},
                evidence=_evidence(rows),
            )

        if request.operation == "top_n":
            if not request.sort_by:
                raise ValueError("top_n必须提供sort_by")
            rows = _sort(rows, request.sort_by, request.sort_order)[: request.limit]
            return QueryResponse(
                answer=f"已按{request.sort_by}返回Top {len(rows)}商品",
                rows=rows,
                metrics={"matched_count": len(rows), "sort_by": request.sort_by},
                evidence=_evidence(rows),
            )

        if request.operation == "aggregate":
            return _aggregate(rows, request)

        if request.operation == "price_band":
            counter = Counter(str(row.get("price_band") or "未知") for row in rows)
            result = dict(sorted(counter.items()))
            return QueryResponse(
                answer="已完成价格区间统计",
                metrics={"group_by": "price_band", "result": result},
                evidence=_evidence(rows),
            )

        if request.operation == "keyword_frequency":
            counter = Counter()
            for row in rows:
                for keyword in str(row.get("hit_keywords") or "").split("/"):
                    if keyword:
                        counter[keyword] += 1
            result = dict(counter.most_common(request.limit))
            return QueryResponse(
                answer="已完成标题卖点关键词统计",
                metrics={"field": "hit_keywords", "result": result},
                evidence=_evidence(rows),
            )

        if request.operation == "compare":
            if not request.items:
                raise ValueError("compare必须提供items，可填写商品链接或商品名称")
            selected = [
                row
                for row in rows
                if row.get("product_url") in request.items or row.get("product_name") in request.items
            ]
            return QueryResponse(
                answer=f"找到{len(selected)}个待对比商品",
                rows=selected,
                metrics={"requested_count": len(request.items), "matched_count": len(selected)},
                evidence=_evidence(selected),
                warning="部分商品可能因名称或链接不完全匹配而未找到" if len(selected) < len(request.items) else "",
            )

        raise ValueError(f"不支持的操作：{request.operation}")
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
