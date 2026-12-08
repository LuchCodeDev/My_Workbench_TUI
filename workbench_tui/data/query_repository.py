"""query_repository.py — Ejecuta statements y los convierte en QueryResult."""

from __future__ import annotations

from workbench_tui.data.connection import MySQLConnection
from workbench_tui.data.models import QueryResult
from workbench_tui.data.sql import returns_rows


class QueryRepository:

    def __init__(self, conn: MySQLConnection):
        self._conn = conn

    def run(self, stmt: str) -> QueryResult:
        """Ejecuta UN statement. Los errores SQL vienen en el resultado."""
        cur = self._conn.cursor()
        try:
            cur.execute(stmt)
            if returns_rows(stmt):
                cols = [d[0] for d in cur.description] if cur.description else []
                rows = cur.fetchall()
                return QueryResult(
                    columns=cols, rows=rows,
                    message=f"✅ {len(rows)} fila(s) devuelta(s).",
                    success=True,
                )
            self._conn.commit()
            return QueryResult(
                message=f"✅ OK — {cur.rowcount} fila(s) afectada(s).",
                affected=cur.rowcount,
                success=True,
            )
        except Exception as e:
            return QueryResult(message=f"❌ {e}", success=False)
        finally:
            cur.close()
