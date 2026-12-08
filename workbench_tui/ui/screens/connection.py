"""
connection.py — Formulario de conexión.
Al conectar con éxito se cierra devolviendo los ConnectionParams usados.
"""

from __future__ import annotations

from textual import events, on, work
from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static

from workbench_tui.config import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_USER
from workbench_tui.data import ConnectionParams
from workbench_tui.services import ConnectionService


class ConnectionScreen(ModalScreen[ConnectionParams]):

    CSS_PATH = "../styles/connection.tcss"

    def __init__(self, connection: ConnectionService):
        super().__init__()
        self._connection = connection

    def compose(self) -> ComposeResult:
        with Container(id="conn-box"):
            yield Static("🔌  MySQLTUI — Conectar", id="conn-title")
            yield Label("Host",                     classes="lbl")
            yield Input(value=DEFAULT_HOST,         id="host")
            yield Label("Puerto",                   classes="lbl")
            yield Input(value=str(DEFAULT_PORT),    id="port")
            yield Label("Usuario",                  classes="lbl")
            yield Input(value=DEFAULT_USER,         id="user")
            yield Label("Contraseña",               classes="lbl")
            yield Input(password=True,              id="password")
            yield Label("Base de datos (opcional)", classes="lbl")
            yield Input(placeholder="mi_database",  id="database")
            yield Static("", id="conn-error")
            with Horizontal(id="btn-row"):
                yield Button("⚡ Conectar", id="btn-connect", variant="primary")
                yield Button("✕ Salir",    id="btn-cancel",  variant="error")

    def on_mount(self): self.query_one("#host").focus()

    def on_key(self, e: events.Key):
        if e.key == "enter": self._submit()

    @on(Button.Pressed, "#btn-connect")
    def pressed_connect(self): self._submit()

    @on(Button.Pressed, "#btn-cancel")
    def pressed_cancel(self): self.app.exit()

    def _submit(self):
        try:
            params = self._connection.build_params(
                host=self.query_one("#host", Input).value,
                port=self.query_one("#port", Input).value,
                user=self.query_one("#user", Input).value,
                password=self.query_one("#password", Input).value,
                database=self.query_one("#database", Input).value,
            )
        except ValueError as e:
            self.show_error(str(e)); return
        self.show_error("")
        self._try_connect(params)

    @work(thread=True)
    def _try_connect(self, params: ConnectionParams):
        try:
            self._connection.connect(params)
        except Exception as e:
            self.app.call_from_thread(self.show_error, str(e))
            return
        self.app.call_from_thread(self.dismiss, params)

    def show_error(self, msg: str):
        self.query_one("#conn-error", Static).update(msg)
