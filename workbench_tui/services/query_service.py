"""query_service.py — Ejecución de consultas escritas por el usuario."""

from __future__ import annotations

from dataclasses import dataclass, field

from workbench_tui.config import TABLE_PREVIEW_LIMIT
from workbench_tui.data import QueryRepository, QueryResult
from workbench_tui.data import sql as sqlgen


@dataclass
class ExecutionSummary:
    """Lo que la UI necesita mostrar tras ejecutar un bloque de SQL."""
    columns:  list[str]           = field(default_factory=list)
    rows:     list[tuple] | None  = None    # None → no hubo SELECT
    messages: list[str]           = field(default_factory=list)


class QueryService:

    def __init__(self, queries: QueryRepository):
        self._queries = queries

    def execute(self, sql: str) -> list[QueryResult]:
        """Ejecuta uno o varios statements separados por ';'."""
        return [self._queries.run(stmt) for stmt in sqlgen.split_statements(sql)]

    def execute_and_summarize(self, sql: str) -> ExecutionSummary:
        """
        Ejecuta el bloque y se queda con el último SELECT para la tabla;
        todos los mensajes van al log.
        """
        results = self.execute(sql)
        last_select = None
        for r in results:
            if r.columns:
                last_select = r
        return ExecutionSummary(
            columns=last_select.columns if last_select else [],
            rows=last_select.rows if last_select else None,
            messages=[r.message for r in results],
        )

    @staticmethod
    def table_preview_sql(db: str, table: str) -> str:
        return sqlgen.select_preview(db, table, TABLE_PREVIEW_LIMIT)
