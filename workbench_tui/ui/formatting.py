"""formatting.py — Cómo se muestra cada valor en las tablas."""


def format_cell(v) -> str:
    if v is None:            return "NULL"
    if isinstance(v, bytes): return f"<BLOB {len(v)}B>"
    return str(v)
