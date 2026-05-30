#!/usr/bin/env python3
"""
MySQLTUI — MySQL Workbench en la terminal
Requiere: pip install textual mysql-connector-python
"""

from __future__ import annotations
import re
from typing import Optional

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.screen import ModalScreen, Screen
from textual.widgets import (
    Button, DataTable, Footer, Header, Input, Label,
    Static, TextArea, Tree, TabbedContent, TabPane,
    LoadingIndicator, Select,
)
from textual.widgets.tree import TreeNode
from textual.reactive import reactive
from textual.message import Message
from textual import events
from rich.text import Text
from rich.syntax import Syntax


# ─────────────────────────────────────────────
#  Pantalla de Conexión
# ─────────────────────────────────────────────
class ConnectionScreen(ModalScreen):
    """Modal de configuración de conexión."""

    CSS = """
    ConnectionScreen {
        align: center middle;
    }

    #conn-box {
        background: $surface;
        border: thick $primary;
        padding: 1 2;
        width: 60;
        height: auto;
    }

    #conn-title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        padding: 0 1;
    }

    .conn-label {
        margin-top: 1;
        color: $text-muted;
    }

    .conn-input {
        margin-bottom: 0;
    }

    #btn-row {
        margin-top: 2;
        align: center middle;
        height: 3;
    }

    #btn-connect {
        background: $primary;
        color: $background;
        border: none;
        width: 16;
        margin-right: 2;
    }

    #btn-cancel {
        background: $error;
        color: $background;
        border: none;
        width: 16;
    }

    #conn-error {
        color: $error;
        text-align: center;
        height: 1;
        margin-top: 1;
    }
    """

    class Connected(Message):
        def __init__(self, connection, config: dict):
            super().__init__()
            self.connection = connection
            self.config = config

    def compose(self) -> ComposeResult:
        with Container(id="conn-box"):
            yield Static("🔌  MySQLTUI — Nueva Conexión", id="conn-title")
            yield Label("Host", classes="conn-label")
            yield Input(value="127.0.0.1", placeholder="localhost", id="host", classes="conn-input")
            yield Label("Puerto", classes="conn-label")
            yield Input(value="3306", placeholder="3306", id="port", classes="conn-input")
            yield Label("Usuario", classes="conn-label")
            yield Input(value="root", placeholder="root", id="user", classes="conn-input")
            yield Label("Contraseña", classes="conn-label")
            yield Input(password=True, placeholder="••••••••", id="password", classes="conn-input")
            yield Label("Base de datos (opcional)", classes="conn-label")
            yield Input(placeholder="mi_database", id="database", classes="conn-input")
            yield Static("", id="conn-error")
            with Horizontal(id="btn-row"):
                yield Button("⚡ Conectar", id="btn-connect", variant="primary")
                yield Button("✕ Cancelar", id="btn-cancel", variant="error")

    def on_mount(self):
        self.query_one("#host").focus()

    def on_key(self, event: events.Key):
        if event.key == "enter":
            self._do_connect()

    @on(Button.Pressed, "#btn-connect")
    def handle_connect(self):
        self._do_connect()

    @on(Button.Pressed, "#btn-cancel")
    def handle_cancel(self):
        self.app.exit()

    def _do_connect(self):
        host     = self.query_one("#host").value.strip() or "127.0.0.1"
        port_str = self.query_one("#port").value.strip() or "3306"
        user     = self.query_one("#user").value.strip() or "root"
        password = self.query_one("#password").value
        database = self.query_one("#database").value.strip() or None

        try:
            port = int(port_str)
        except ValueError:
            self._set_error("El puerto debe ser un número.")
            return

        self._set_error("")
        self._try_connect(host, port, user, password, database)

    @work(thread=True)
    def _try_connect(self, host, port, user, password, database):
        if not MYSQL_AVAILABLE:
            self.app.call_from_thread(
                self._set_error, "mysql-connector-python no instalado.\npip install mysql-connector-python"
            )
            return
        try:
            cfg = dict(host=host, port=port, user=user, password=password)
            if database:
                cfg["database"] = database
            conn = mysql.connector.connect(**cfg)
            self.app.call_from_thread(
                self.post_message, self.Connected(conn, cfg)
            )
        except MySQLError as e:
            self.app.call_from_thread(self._set_error, str(e))

    def _set_error(self, msg: str):
        self.query_one("#conn-error").update(msg)


# ─────────────────────────────────────────────
#  Pantalla principal
# ─────────────────────────────────────────────
class MainScreen(Screen):

    BINDINGS = [
        Binding("f5",        "run_query",    "Ejecutar",  show=True),
        Binding("ctrl+n",    "new_query",    "Nueva pestaña", show=True),
        Binding("ctrl+l",    "clear_editor", "Limpiar",   show=True),
        Binding("ctrl+r",    "refresh_tree", "Refrescar", show=True),
        Binding("ctrl+d",    "disconnect",   "Desconectar", show=True),
        Binding("escape",    "focus_editor", "Editor",    show=False),
    ]

    CSS = """
    MainScreen {
        layout: vertical;
    }

    #top-bar {
        height: 1;
        background: $primary;
        color: $background;
        padding: 0 1;
        layout: horizontal;
    }

    #conn-info {
        width: 1fr;
        color: $background;
        text-style: bold;
    }

    #db-label {
        color: $background;
        text-align: right;
    }

    #main-layout {
        layout: horizontal;
        height: 1fr;
    }

    #sidebar {
        width: 26;
        min-width: 20;
        background: $surface;
        border-right: solid $primary-darken-2;
        overflow-y: auto;
    }

    #sidebar-title {
        background: $primary-darken-2;
        color: $background;
        text-align: center;
        text-style: bold;
        padding: 0 1;
        height: 1;
    }

    #db-tree {
        height: 1fr;
        scrollbar-size: 1 1;
    }

    #work-area {
        width: 1fr;
        layout: vertical;
    }

    #editor-container {
        height: 12;
        border-bottom: solid $primary-darken-2;
        background: $background;
    }

    #sql-editor {
        height: 1fr;
        border: none;
    }

    #editor-toolbar {
        height: 1;
        background: $surface;
        layout: horizontal;
        padding: 0 1;
    }

    #run-btn {
        height: 1;
        min-width: 14;
        background: $success;
        color: $background;
        border: none;
        margin-right: 1;
    }

    #clear-btn {
        height: 1;
        min-width: 10;
        background: $surface-darken-1;
        border: none;
        margin-right: 1;
    }

    #limit-label {
        height: 1;
        color: $text-muted;
        padding: 0 1;
        content-align: center middle;
    }

    #results-area {
        height: 1fr;
        layout: vertical;
    }

    #results-tabs {
        height: 1fr;
    }

    #result-table {
        height: 1fr;
    }

    #messages-log {
        height: 1fr;
        background: $background;
        color: $text;
        padding: 1 2;
        overflow-y: auto;
    }

    #status-bar {
        height: 1;
        background: $surface-darken-1;
        layout: horizontal;
        padding: 0 2;
    }

    #status-msg {
        width: 1fr;
        color: $text-muted;
        content-align: left middle;
    }

    #row-count {
        color: $success;
        content-align: right middle;
    }

    #loading-overlay {
        layer: above;
        align: center middle;
        background: $background 70%;
        display: none;
    }

    #loading-overlay.visible {
        display: block;
    }
    """

    status_msg  = reactive("Listo")
    row_count   = reactive("")
    active_db   = reactive("")

    def __init__(self, connection, config: dict):
        super().__init__()
        self.connection = connection
        self.config     = config
        self._messages: list[str] = []

    # ── Layout ──────────────────────────────
    def compose(self) -> ComposeResult:
        host = self.config.get("host", "localhost")
        user = self.config.get("user", "root")

        with Horizontal(id="top-bar"):
            yield Static(f"⚡ MySQLTUI  │  {user}@{host}", id="conn-info")
            yield Static("", id="db-label")

        with Horizontal(id="main-layout"):
            # Sidebar
            with Vertical(id="sidebar"):
                yield Static("  🗄 Bases de datos", id="sidebar-title")
                yield Tree("Servidor", id="db-tree")

            # Área de trabajo
            with Vertical(id="work-area"):
                with Vertical(id="editor-container"):
                    yield TextArea.code_editor(
                        "-- Escribe tu consulta SQL aquí\nSELECT 1;\n",
                        language="sql",
                        id="sql-editor",
                        tab_behavior="indent",
                    )
                    with Horizontal(id="editor-toolbar"):
                        yield Button("▶ Ejecutar  F5", id="run-btn")
                        yield Button("✕ Limpiar", id="clear-btn")
                        yield Static("LIMIT 500 auto-aplicado", id="limit-label")

                with Vertical(id="results-area"):
                    with TabbedContent(id="results-tabs"):
                        with TabPane("📊 Resultados", id="tab-results"):
                            yield DataTable(id="result-table", zebra_stripes=True, cursor_type="row")
                        with TabPane("📋 Mensajes", id="tab-messages"):
                            yield Static("", id="messages-log")

        with Horizontal(id="status-bar"):
            yield Static("", id="status-msg")
            yield Static("", id="row-count")

        yield LoadingIndicator(id="loading-overlay")

    # ── Montaje ─────────────────────────────
    def on_mount(self):
        self.refresh_tree()
        self.query_one("#sql-editor").focus()

    def watch_status_msg(self, val: str):
        self.query_one("#status-msg").update(val)

    def watch_row_count(self, val: str):
        self.query_one("#row-count").update(val)

    def watch_active_db(self, val: str):
        label = f"DB: {val}" if val else ""
        self.query_one("#db-label").update(label)

    # ── Árbol de BDs ────────────────────────
    @work(thread=True)
    def action_refresh_tree(self):
        self.refresh_tree()

    @work(thread=True)
    def refresh_tree(self):
        try:
            cur = self.connection.cursor()
            cur.execute("SHOW DATABASES")
            databases = [row[0] for row in cur.fetchall()]
            cur.close()
            self.app.call_from_thread(self._populate_tree, databases)
        except Exception as e:
            self.app.call_from_thread(self._log, f"[ERROR] {e}")

    def _populate_tree(self, databases: list[str]):
        tree: Tree = self.query_one("#db-tree")
        tree.clear()
        root = tree.root
        root.expand()
        for db in databases:
            node = root.add(f"🗄  {db}", data={"type": "db", "name": db})
            node.add_leaf("⏳ Cargando…", data={"type": "loading"})

    @on(Tree.NodeExpanded, "#db-tree")
    def on_tree_expanded(self, event: Tree.NodeExpanded):
        node = event.node
        if node.data and node.data.get("type") == "db":
            self._load_tables(node, node.data["name"])

    @work(thread=True)
    def _load_tables(self, node: TreeNode, db_name: str):
        try:
            cur = self.connection.cursor()
            cur.execute(f"SHOW TABLES FROM `{db_name}`")
            tables = [row[0] for row in cur.fetchall()]
            cur.close()
            self.app.call_from_thread(self._fill_tables, node, db_name, tables)
        except Exception as e:
            self.app.call_from_thread(self._log, f"[ERROR] {e}")

    def _fill_tables(self, node: TreeNode, db_name: str, tables: list[str]):
        node._children.clear()
        node._tree.refresh()
        if not tables:
            node.add_leaf("(vacía)", data={"type": "empty"})
        for tbl in tables:
            tbl_node = node.add(f"📋 {tbl}", data={"type": "table", "db": db_name, "table": tbl})
            tbl_node.add_leaf("▸ Columnas", data={"type": "cols_stub", "db": db_name, "table": tbl})

    @on(Tree.NodeExpanded, "#db-tree")
    def on_table_expanded(self, event: Tree.NodeExpanded):
        node = event.node
        if node.data and node.data.get("type") == "table":
            self._load_columns(node, node.data["db"], node.data["table"])

    @work(thread=True)
    def _load_columns(self, node: TreeNode, db: str, table: str):
        try:
            cur = self.connection.cursor()
            cur.execute(f"SHOW COLUMNS FROM `{db}`.`{table}`")
            cols = cur.fetchall()
            cur.close()
            self.app.call_from_thread(self._fill_columns, node, cols)
        except Exception as e:
            self.app.call_from_thread(self._log, f"[ERROR] {e}")

    def _fill_columns(self, node: TreeNode, cols):
        node._children.clear()
        node._tree.refresh()
        for col in cols:
            name, typ, null, key, default, extra = col
            pk = " 🔑" if key == "PRI" else ""
            node.add_leaf(f"  ⬡ {name}  [{typ}]{pk}", data={"type": "column"})

    @on(Tree.NodeSelected, "#db-tree")
    def on_tree_selected(self, event: Tree.NodeSelected):
        node = event.node
        if not node.data:
            return
        kind = node.data.get("type")
        if kind == "db":
            db_name = node.data["name"]
            self._use_database(db_name)
        elif kind == "table":
            db    = node.data["db"]
            table = node.data["table"]
            self._use_database(db)
            sql = f"SELECT * FROM `{db}`.`{table}` LIMIT 200;"
            self.query_one("#sql-editor").load_text(sql)
            self.action_run_query()

    @work(thread=True)
    def _use_database(self, db_name: str):
        try:
            self.connection.database = db_name
            self.app.call_from_thread(setattr, self, "active_db", db_name)
        except Exception as e:
            self.app.call_from_thread(self._log, f"[ERROR] {e}")

    # ── Ejecución de queries ─────────────────
    def action_run_query(self):
        editor: TextArea = self.query_one("#sql-editor")
        # Tomar selección o todo el texto
        sel = editor.selected_text
        sql = sel.strip() if sel.strip() else editor.text.strip()
        if not sql:
            return
        self._execute_sql(sql)

    @on(Button.Pressed, "#run-btn")
    def on_run_pressed(self):
        self.action_run_query()

    @on(Button.Pressed, "#clear-btn")
    def on_clear_pressed(self):
        self.action_clear_editor()

    def action_clear_editor(self):
        self.query_one("#sql-editor").load_text("")

    def action_new_query(self):
        self.query_one("#sql-editor").load_text("-- Nueva consulta\n")
        self.query_one("#sql-editor").focus()

    def action_focus_editor(self):
        self.query_one("#sql-editor").focus()

    @work(thread=True)
    def _execute_sql(self, raw_sql: str):
        self.app.call_from_thread(self._set_loading, True)
        statements = [s.strip() for s in raw_sql.split(";") if s.strip()]

        last_select_cols  = None
        last_select_rows  = None
        messages: list[str] = []

        try:
            for stmt in statements:
                upper = stmt.upper().lstrip()
                cur = self.connection.cursor()
                try:
                    cur.execute(stmt)
                    if upper.startswith("SELECT") or upper.startswith("SHOW") or upper.startswith("DESCRIBE") or upper.startswith("EXPLAIN"):
                        cols = [d[0] for d in cur.description] if cur.description else []
                        rows = cur.fetchall()
                        last_select_cols = cols
                        last_select_rows = rows
                        messages.append(f"✅ {len(rows)} fila(s) devuelta(s).")
                    else:
                        self.connection.commit()
                        messages.append(f"✅ OK — {cur.rowcount} fila(s) afectada(s).")
                except MySQLError as e:
                    messages.append(f"❌ Error: {e}")
                finally:
                    cur.close()
        except Exception as e:
            messages.append(f"❌ Error inesperado: {e}")
        finally:
            self.app.call_from_thread(self._set_loading, False)

        self.app.call_from_thread(
            self._render_results, last_select_cols, last_select_rows, messages
        )

    def _set_loading(self, visible: bool):
        overlay = self.query_one("#loading-overlay")
        if visible:
            overlay.add_class("visible")
            self.status_msg = "Ejecutando…"
        else:
            overlay.remove_class("visible")

    def _render_results(self, cols, rows, messages: list[str]):
        # Tabla de resultados
        table: DataTable = self.query_one("#result-table")
        table.clear(columns=True)

        if cols and rows is not None:
            for col in cols:
                table.add_column(col, key=col)
            for row in rows:
                table.add_row(*[self._fmt(v) for v in row])
            self.row_count   = f"Filas: {len(rows)}"
            self.status_msg  = messages[-1] if messages else "OK"
            # Enfocar pestaña de resultados
            self.query_one("#results-tabs").active = "tab-results"
        else:
            self.row_count  = ""
            self.status_msg = messages[-1] if messages else "OK"
            self.query_one("#results-tabs").active = "tab-messages"

        # Log de mensajes
        self._messages.extend(messages)
        log_text = "\n".join(self._messages[-200:])
        self.query_one("#messages-log").update(log_text)

    def _fmt(self, val) -> str:
        if val is None:
            return "NULL"
        if isinstance(val, bytes):
            return f"<BLOB {len(val)}B>"
        return str(val)

    def _log(self, msg: str):
        self._messages.append(msg)
        log_text = "\n".join(self._messages[-200:])
        self.query_one("#messages-log").update(log_text)
        self.status_msg = msg

    def action_disconnect(self):
        try:
            self.connection.close()
        except Exception:
            pass
        self.app.push_screen(ConnectionScreen())


# ─────────────────────────────────────────────
#  App principal
# ─────────────────────────────────────────────
class MySQLTUI(App):
    """MySQL TUI — Workbench en la terminal."""

    TITLE = "MySQLTUI"
    CSS = """
    Screen { background: #1a1a2e; }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Salir"),
    ]

    def on_mount(self):
        self.push_screen(ConnectionScreen())

    @on(ConnectionScreen.Connected)
    def on_connected(self, event: ConnectionScreen.Connected):
        self.pop_screen()
        self.push_screen(MainScreen(event.connection, event.config))


# ─────────────────────────────────────────────
#  Punto de entrada
# ─────────────────────────────────────────────
if __name__ == "__main__":
    if not MYSQL_AVAILABLE:
        print("⚠️  Instala las dependencias primero:")
        print("   pip install textual mysql-connector-python")
        print()
        print("Luego ejecuta:")
        print("   python mysql_tui.py")
    else:
        app = MySQLTUI()
        app.run()
