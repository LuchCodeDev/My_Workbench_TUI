"""
app.py — Punto de entrada.
Arma las capas (datos → servicios → UI) y controla el flujo de pantallas:
Conexión → Principal → (desconectar) → Conexión …
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):   # permite también:  python workbench_tui/app.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from textual.app import App
from textual.binding import Binding

from workbench_tui.config import APP_CSS, APP_TITLE
from workbench_tui.data import (
    MYSQL_AVAILABLE, ConnectionParams, MySQLConnection,
    QueryRepository, SchemaRepository,
)
from workbench_tui.services import ConnectionService, QueryService, SchemaService
from workbench_tui.ui.screens import ConnectionScreen, MainScreen


class MySQLTUI(App):
    TITLE    = APP_TITLE
    CSS      = APP_CSS
    BINDINGS = [Binding("ctrl+q", "quit", "Salir")]

    def __init__(self, connection: MySQLConnection | None = None):
        super().__init__()
        conn = connection or MySQLConnection()
        queries = QueryRepository(conn)
        self.connection_service = ConnectionService(conn)
        self.query_service = QueryService(queries)
        self.schema_service = SchemaService(SchemaRepository(conn), queries)

    def on_mount(self):
        self.show_connection()

    def show_connection(self):
        self.push_screen(ConnectionScreen(self.connection_service), self._on_connected)

    def _on_connected(self, params: ConnectionParams | None):
        if params is None:
            return
        self.push_screen(
            MainScreen(
                connection=self.connection_service,
                queries=self.query_service,
                schema=self.schema_service,
                user=params.user,
                host=params.host,
            ),
            lambda _: self.show_connection(),   # al desconectar
        )


def main() -> int:
    if not MYSQL_AVAILABLE:
        print("⚠️  Instala las dependencias:")
        print("   pip install textual mysql-connector-python")
        return 1
    MySQLTUI().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
