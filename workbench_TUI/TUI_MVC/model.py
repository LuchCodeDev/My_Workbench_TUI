"""
model.py — Capa de datos (MySQL)
Toda la comunicación con MySQL vive aquí.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False


# ──────────────────────────────────────────────
#  Data classes (estructuras de datos)
# ──────────────────────────────────────────────

@dataclass
class ColumnInfo:
    name:     str
    type:     str          # tipo base  (VARCHAR, INT…)
    length:   str          # longitud o precisión
    nullable: bool
    pk:       bool
    ai:       bool
    default:  str
    extra:    str
    index:    int = 0


@dataclass
class QueryResult:
    columns:  list[str]     = field(default_factory=list)
    rows:     list[tuple]   = field(default_factory=list)
    message:  str           = ""
    success:  bool          = True
    affected: int           = 0


# ──────────────────────────────────────────────
#  DatabaseModel
# ──────────────────────────────────────────────

class DatabaseModel:
    """
    Gestiona la conexión y todas las consultas a MySQL.
    No sabe nada de la UI.
    """

    def __init__(self):
        self._conn = None

    # ── Conexión ──────────────────────────────

    def connect(self, host: str, port: int, user: str,
                password: str, database: str | None = None) -> None:
        """Lanza MySQLError si falla."""
        if not MYSQL_AVAILABLE:
            raise RuntimeError(
                "mysql-connector-python no instalado.\n"
                "Ejecuta:  pip install mysql-connector-python"
            )
        cfg = dict(host=host, port=port, user=user, password=password)
        if database:
            cfg["database"] = database
        self._conn = mysql.connector.connect(**cfg)

    def disconnect(self) -> None:
        if self._conn:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    @property
    def is_connected(self) -> bool:
        return self._conn is not None and self._conn.is_connected()

    def set_database(self, db: str) -> None:
        self._assert_conn()
        self._conn.database = db

    # ── Exploración del esquema ───────────────

    def list_databases(self) -> list[str]:
        self._assert_conn()
        return self._fetchcol("SHOW DATABASES")

    def list_tables(self, db: str) -> list[str]:
        self._assert_conn()
        return self._fetchcol(f"SHOW TABLES FROM `{db}`")

    def list_columns(self, db: str, table: str) -> list[ColumnInfo]:
        """
        Devuelve info básica de columnas (para el árbol lateral).
        Usa SHOW COLUMNS que sólo devuelve 6 campos — sin ambigüedad.
        """
        self._assert_conn()
        cur = self._conn.cursor()
        cur.execute(f"SHOW COLUMNS FROM `{db}`.`{table}`")
        rows = cur.fetchall()
        cur.close()
        result = []
        for i, row in enumerate(rows):
            # SHOW COLUMNS → Field, Type, Null, Key, Default, Extra
            name    = row[0]
            raw_typ = row[1]
            null    = row[2]
            key     = row[3]
            default = row[4] or ""
            extra   = row[5] or ""
            base, length = self._parse_type(raw_typ)
            result.append(ColumnInfo(
                name=name, type=base, length=length,
                nullable=(null == "YES"),
                pk=(key == "PRI"),
                ai=("auto_increment" in extra.lower()),
                default=str(default),
                extra=extra,
                index=i,
            ))
        return result

    def list_columns_full(self, db: str, table: str) -> list[ColumnInfo]:
        """
        Devuelve info completa de columnas (para el editor de estructura).
        Usa SHOW FULL COLUMNS → 9 campos; los accedemos por índice fijo.
        """
        self._assert_conn()
        cur = self._conn.cursor()
        cur.execute(f"SHOW FULL COLUMNS FROM `{db}`.`{table}`")
        rows = cur.fetchall()
        cur.close()
        result = []
        for i, row in enumerate(rows):
            # SHOW FULL COLUMNS:
            # 0=Field  1=Type  2=Collation  3=Null  4=Key
            # 5=Default  6=Extra  7=Privileges  8=Comment
            name    = str(row[0])
            raw_typ = str(row[1])
            null    = str(row[3])
            key     = str(row[4])
            default = str(row[5]) if row[5] is not None else ""
            extra   = str(row[6]) if row[6] is not None else ""
            base, length = self._parse_type(raw_typ)
            result.append(ColumnInfo(
                name=name, type=base, length=length,
                nullable=(null == "YES"),
                pk=(key == "PRI"),
                ai=("auto_increment" in extra.lower()),
                default=default,
                extra=extra,
                index=i,
            ))
        return result

    # ── Ejecución de consultas ────────────────

    def execute_query(self, sql: str, limit: int = 500) -> list[QueryResult]:
        """
        Ejecuta uno o varios statements separados por ';'.
        Devuelve una lista de QueryResult (uno por statement).
        """
        self._assert_conn()
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        results: list[QueryResult] = []
        for stmt in statements:
            results.append(self._run_one(stmt))
        return results

    def _run_one(self, stmt: str) -> QueryResult:
        upper = stmt.upper().lstrip()
        cur   = self._conn.cursor()
        try:
            cur.execute(stmt)
            is_select = any(upper.startswith(k)
                            for k in ("SELECT", "SHOW", "DESCRIBE", "EXPLAIN"))
            if is_select:
                cols = [d[0] for d in cur.description] if cur.description else []
                rows = cur.fetchall()
                return QueryResult(
                    columns=cols, rows=rows,
                    message=f"✅ {len(rows)} fila(s) devuelta(s).",
                    success=True,
                )
            else:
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

    # ── ALTER TABLE helpers ───────────────────

    def alter_add_column(self, db: str, table: str,
                         col: ColumnInfo) -> QueryResult:
        sql = (f"ALTER TABLE `{db}`.`{table}` "
               f"ADD COLUMN {self._col_def(col)};")
        return self._run_one(sql)

    def alter_modify_column(self, db: str, table: str,
                            old_name: str, col: ColumnInfo) -> QueryResult:
        sql = (f"ALTER TABLE `{db}`.`{table}` "
               f"CHANGE COLUMN `{old_name}` {self._col_def(col)};")
        return self._run_one(sql)

    def alter_drop_column(self, db: str, table: str,
                          col_name: str) -> QueryResult:
        sql = (f"ALTER TABLE `{db}`.`{table}` "
               f"DROP COLUMN `{col_name}`;")
        return self._run_one(sql)

    # ── Helpers privados ──────────────────────

    def _assert_conn(self):
        if not self.is_connected:
            raise RuntimeError("No hay conexión activa a MySQL.")

    def _fetchcol(self, sql: str) -> list[str]:
        cur = self._conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        return [str(r[0]) for r in rows]

    @staticmethod
    def _parse_type(raw: str) -> tuple[str, str]:
        """Separa 'VARCHAR(255)' → ('VARCHAR', '255')."""
        import re
        m = re.match(r"(\w+)(?:\((.+)\))?", raw)
        if m:
            return m.group(1).upper(), (m.group(2) or "")
        return raw.upper(), ""

    @staticmethod
    def _col_def(col: ColumnInfo) -> str:
        """Genera la definición SQL de una columna."""
        full_type = col.type
        if col.length:
            full_type = f"{col.type}({col.length})"
        null_part = "NULL"     if col.nullable else "NOT NULL"
        ai_part   = " AUTO_INCREMENT" if col.ai else ""
        def_part  = f" DEFAULT '{col.default}'" if col.default else ""
        return f"`{col.name}` {full_type} {null_part}{def_part}{ai_part}"
