"""connection.py — Dueño único de la conexión a MySQL."""

from __future__ import annotations

from workbench_tui.data.models import ConnectionParams

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False


class MySQLConnection:
    """Abre, cierra y expone la conexión activa."""

    def __init__(self):
        self._conn = None

    def connect(self, params: ConnectionParams) -> None:
        """Lanza la excepción del conector si falla."""
        if not MYSQL_AVAILABLE:
            raise RuntimeError(
                "mysql-connector-python no instalado.\n"
                "Ejecuta:  pip install mysql-connector-python"
            )
        self._conn = mysql.connector.connect(**params.as_connector_kwargs())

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

    def cursor(self):
        self._assert_conn()
        return self._conn.cursor()

    def commit(self) -> None:
        self._conn.commit()

    def _assert_conn(self):
        if not self.is_connected:
            raise RuntimeError("No hay conexión activa a MySQL.")
