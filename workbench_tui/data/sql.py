"""
sql.py — Construcción y análisis de SQL (funciones puras, sin conexión).
"""

from __future__ import annotations

import re

from workbench_tui.data.models import ColumnInfo

_ROW_RETURNING = ("SELECT", "SHOW", "DESCRIBE", "EXPLAIN")


def split_statements(sql: str) -> list[str]:
    """Separa un bloque en statements por ';' (ignora los vacíos)."""
    return [s.strip() for s in sql.split(";") if s.strip()]


def returns_rows(stmt: str) -> bool:
    """True si el statement devuelve un conjunto de filas."""
    upper = stmt.upper().lstrip()
    return any(upper.startswith(k) for k in _ROW_RETURNING)


def parse_type(raw: str) -> tuple[str, str]:
    """Separa 'VARCHAR(255)' → ('VARCHAR', '255')."""
    m = re.match(r"(\w+)(?:\((.+)\))?", raw)
    if m:
        return m.group(1).upper(), (m.group(2) or "")
    return raw.upper(), ""


def column_definition(col: ColumnInfo) -> str:
    """Genera la definición SQL de una columna."""
    full_type = col.type
    if col.length:
        full_type = f"{col.type}({col.length})"
    null_part = "NULL"     if col.nullable else "NOT NULL"
    ai_part   = " AUTO_INCREMENT" if col.ai else ""
    def_part  = f" DEFAULT '{col.default}'" if col.default else ""
    return f"`{col.name}` {full_type} {null_part}{def_part}{ai_part}"


# ── Sentencias ─────────────────────────────────

def select_preview(db: str, table: str, limit: int) -> str:
    return f"SELECT * FROM `{db}`.`{table}` LIMIT {limit};"


def add_column(db: str, table: str, col: ColumnInfo) -> str:
    return f"ALTER TABLE `{db}`.`{table}` ADD COLUMN {column_definition(col)};"


def change_column(db: str, table: str, old_name: str, col: ColumnInfo) -> str:
    return (f"ALTER TABLE `{db}`.`{table}` "
            f"CHANGE COLUMN `{old_name}` {column_definition(col)};")


def drop_column(db: str, table: str, col_name: str) -> str:
    return f"ALTER TABLE `{db}`.`{table}` DROP COLUMN `{col_name}`;"
