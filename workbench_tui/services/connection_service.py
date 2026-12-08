"""connection_service.py — Validar datos de conexión, conectar y desconectar."""

from __future__ import annotations

from workbench_tui.config import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_USER
from workbench_tui.data import ConnectionParams, MySQLConnection


class ConnectionService:

    def __init__(self, conn: MySQLConnection):
        self._conn = conn

    @staticmethod
    def build_params(host: str, port: str, user: str,
                     password: str, database: str) -> ConnectionParams:
        """
        Normaliza lo escrito en el formulario (vacío → valor por defecto).
        Lanza ValueError si el puerto no es un número.
        """
        try:
            port_num = int(port.strip() or DEFAULT_PORT)
        except ValueError:
            raise ValueError("El puerto debe ser un número.") from None
        return ConnectionParams(
            host=host.strip() or DEFAULT_HOST,
            port=port_num,
            user=user.strip() or DEFAULT_USER,
            password=password,
            database=database.strip() or None,
        )

    def connect(self, params: ConnectionParams) -> None:
        self._conn.connect(params)

    def disconnect(self) -> None:
        self._conn.disconnect()

    def use_database(self, db: str) -> None:
        self._conn.set_database(db)
