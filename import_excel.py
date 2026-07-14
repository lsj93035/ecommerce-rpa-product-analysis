"""Import the existing Raw_Data sheet into a local SQLite database."""

from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


COLUMNS = [
    ("platform", "TEXT"),
    ("keyword", "TEXT"),
    ("product_name", "TEXT"),
    ("price", "TEXT"),
    ("shop_name", "TEXT"),
    ("comment_count", "TEXT"),
    ("promotion", "TEXT"),
    ("product_url", "TEXT"),
    ("collect_time", "TEXT"),
    ("price_numeric", "REAL"),
    ("price_band", "TEXT"),
    ("comment_count_numeric", "INTEGER"),
    ("shop_type", "TEXT"),
    ("dedupe_key", "TEXT"),
    ("is_duplicate", "TEXT"),
    ("hit_keywords", "TEXT"),
    ("rank_score", "REAL"),
    ("recommend_reason", "TEXT"),
]


def _clean(value: Any) -> Any:
    return value.strip() if isinstance(value, str) else value


def import_excel(excel_path: Path, db_path: Path) -> int:
    """Replace the local products table with the workbook's Raw_Data rows."""
    workbook = load_workbook(excel_path, read_only=True, data_only=True)
    if "Raw_Data" not in workbook.sheetnames:
        raise ValueError("Excel文件缺少 Raw_Data 工作表")

    sheet = workbook["Raw_Data"]
    headers = [str(value or "").strip() for value in next(sheet.iter_rows(values_only=True))]
    expected = [name for name, _ in COLUMNS]
    if headers[: len(expected)] != expected:
        raise ValueError(f"Raw_Data表头不匹配，期望前18列为：{expected}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        column_sql = ", ".join(f"{name} {kind}" for name, kind in COLUMNS)
        connection.execute("DROP TABLE IF EXISTS products")
        connection.execute(
            f"CREATE TABLE products (id INTEGER PRIMARY KEY AUTOINCREMENT, {column_sql}, "
            "source_file TEXT NOT NULL, imported_at TEXT NOT NULL)"
        )

        names = [name for name, _ in COLUMNS]
        placeholders = ", ".join("?" for _ in names)
        insert_sql = (
            f"INSERT INTO products ({', '.join(names)}, source_file, imported_at) "
            f"VALUES ({placeholders}, ?, ?)"
        )
        imported_at = datetime.now(timezone.utc).isoformat()
        rows = []
        for values in sheet.iter_rows(min_row=2, values_only=True):
            if not any(value not in (None, "") for value in values):
                continue
            row = [_clean(values[index] if index < len(values) else None) for index in range(len(names))]
            rows.append((*row, str(excel_path), imported_at))

        connection.executemany(insert_sql, rows)
        connection.execute("CREATE INDEX idx_products_price ON products(price_numeric)")
        connection.execute("CREATE INDEX idx_products_comments ON products(comment_count_numeric)")
        connection.execute("CREATE INDEX idx_products_url ON products(product_url)")
        connection.commit()
        return len(rows)
    finally:
        connection.close()
        workbook.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Raw_Data from Excel into SQLite")
    parser.add_argument("--excel", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    count = import_excel(args.excel, args.db)
    print(f"Imported {count} rows into {args.db}")


if __name__ == "__main__":
    main()
