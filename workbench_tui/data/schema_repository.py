"""schema_repository.py — Lectura del esquema (bases, tablas, columnas)."""

from __future__ import annotations

from workbench_tui.data.connection import MySQLConnection
from workbench_tui.data.models import ColumnInfo
from workbench_tui.data.sql import parse_type


class SchemaRepository:

    def __init__(self, conn: MySQLConnection):
        self._conn = conn

    def list_databases(self) -> list[str]:
        return self._fetchcol("SHOW DATABASES")

    def list_tables(self, db: str) -> list[str]:
        return self._fetchcol(f"SHOW TABLES FROM `{db}`")

    def list_columns(self, db: str, table: str) -> list[ColumnInfo]:
        """
        Info básica de columnas (para el árbol lateral).
        SHOW COLUMNS → Field, Type, Null, Key, Default, Extra
        """
        rows = self._fetchall(f"SHOW COLUMNS FROM `{db}`.`{table}`")
        return [
            self._to_column(i, name=row[0], raw_type=row[1], null=row[2],
                            key=row[3], default=row[4] or "", extra=row[5] or "")
            for i, row in enumerate(rows)
        ]

    def list_columns_full(self, db: str, table: str) -> list[ColumnInfo]:
        """
        Info completa de columnas (para el editor de estructura).
        SHOW FULL COLUMNS:
        0=Field 1=Type 2=Collation 3=Null 4=Key 5=Default 6=Extra 7=Privileges 8=Comment
        """
        rows = self._fetchall(f"SHOW FULL COLUMNS FROM `{db}`.`{table}`")
        return [
            self._to_column(
                i, name=str(row[0]), raw_type=str(row[1]), null=str(row[3]),
                key=str(row[4]),
                default=str(row[5]) if row[5] is not None else "",
                extra=str(row[6]) if row[6] is not None else "",
            )
            for i, row in enumerate(rows)
        ]

    # ── Helpers privados ──────────────────────

    @staticmethod
    def _to_column(index, *, name, raw_type, null, key, default, extra) -> ColumnInfo:
        base, length = parse_type(raw_type)
        return ColumnInfo(
            name=name, type=base, length=length,
            nullable=(null == "YES"),
            pk=(key == "PRI"),
            ai=("auto_increment" in extra.lower()),
            default=str(default),
            extra=extra,
            index=index,
        )

    def _fetchall(self, sql: str) -> list[tuple]:
        cur = self._conn.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        finally:
            cur.close()

    def _fetchcol(self, sql: str) -> list[str]:
        return [str(r[0]) for r in self._fetchall(sql)]
