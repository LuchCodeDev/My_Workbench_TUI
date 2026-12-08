"""schema_service.py — Explorar el esquema y modificar la estructura de tablas."""

from __future__ import annotations

from workbench_tui.data import ColumnInfo, QueryRepository, QueryResult, SchemaRepository
from workbench_tui.data import sql as sqlgen


class SchemaService:

    def __init__(self, schema: SchemaRepository, queries: QueryRepository):
        self._schema = schema
        self._queries = queries

    # ── Exploración ───────────────────────────

    def list_databases(self) -> list[str]:
        return self._schema.list_databases()

    def list_tables(self, db: str) -> list[str]:
        return self._schema.list_tables(db)

    def list_columns(self, db: str, table: str) -> list[ColumnInfo]:
        return self._schema.list_columns(db, table)

    def list_columns_full(self, db: str, table: str) -> list[ColumnInfo]:
        return self._schema.list_columns_full(db, table)

    # ── ALTER TABLE ───────────────────────────

    def add_column(self, db: str, table: str, col: ColumnInfo) -> QueryResult:
        return self._queries.run(sqlgen.add_column(db, table, col))

    def modify_column(self, db: str, table: str,
                      old_name: str, col: ColumnInfo) -> QueryResult:
        return self._queries.run(sqlgen.change_column(db, table, old_name, col))

    def drop_column(self, db: str, table: str, col_name: str) -> QueryResult:
        return self._queries.run(sqlgen.drop_column(db, table, col_name))

    def save_column(self, db: str, table: str, col: ColumnInfo,
                    original_name: str | None) -> QueryResult:
        """Crea la columna si original_name es None; si no, la modifica."""
        if original_name is None:
            return self.add_column(db, table, col)
        return self.modify_column(db, table, original_name, col)
