"""
main.py — Pantalla principal: árbol lateral + editor SQL + resultados.
Habla con la capa de servicios; las consultas corren en hilos de fondo.
Se cierra (dismiss) cuando el usuario pide desconectarse.
"""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import (
    Button, DataTable, LoadingIndicator, Static,
    TabbedContent, TabPane, TextArea, Tree,
)
from textual.widgets.tree import TreeNode

from workbench_tui.config import MESSAGE_LOG_SIZE
from workbench_tui.services import (
    ConnectionService, ExecutionSummary, QueryService, SchemaService,
)
from workbench_tui.ui.formatting import format_cell
from workbench_tui.ui.screens.help import HelpScreen
from workbench_tui.ui.screens.table_editor import TableEditorScreen
from workbench_tui.ui.widgets import SchemaTree


class MainScreen(Screen):

    BINDINGS = [
        Binding("f5",            "run_query",    "▶ Ejecutar",    show=True),
        Binding("ctrl+n",        "new_query",    "Nueva consulta", show=True),
        Binding("ctrl+l",        "clear_editor", "Limpiar",        show=True),
        Binding("ctrl+r",        "reload_dbs",   "⟳ Recargar",    show=True),
        Binding("ctrl+d",        "disconnect",   "Desconectar",    show=True),
        Binding("f1",            "show_help",    "❓ Ayuda",        show=True),
        Binding("question_mark", "show_help",    "Ayuda",          show=False),
        Binding("escape",        "focus_editor", "Editor",         show=False),
        Binding("e",             "edit_table",   "Editar tabla",   show=False),
    ]

    CSS_PATH = "../styles/main.tcss"

    status_msg = reactive("Listo")
    row_count  = reactive("")
    active_db  = reactive("")

    def __init__(self, *, connection: ConnectionService, queries: QueryService,
                 schema: SchemaService, user: str, host: str):
        super().__init__()
        self._connection = connection
        self._queries = queries
        self._schema = schema
        self._user = user
        self._host = host
        self._last_node: TreeNode | None = None
        self._msg_log: list[str] = []

    # ── Layout ──────────────────────────────
    def compose(self) -> ComposeResult:
        with Horizontal(id="top-bar"):
            yield Static(f"⚡ MySQLTUI  │  {self._user}@{self._host}", id="conn-info")
            yield Static("", id="db-label")
        with Horizontal(id="main-layout"):
            with Vertical(id="sidebar"):
                with Horizontal(id="sidebar-header"):
                    yield Static("🗄 Bases de datos", id="sidebar-title")
                    yield Button("⟳", id="btn-reload", tooltip="Recargar (Ctrl+R)")
                yield SchemaTree(id="db-tree")
                yield Static("E=editar  Enter=ver datos", id="tree-hint")
            with Vertical(id="work-area"):
                with Vertical(id="editor-container"):
                    yield TextArea.code_editor(
                        "-- Escribe tu consulta SQL aquí\nSELECT 1;\n",
                        language="sql", id="sql-editor", tab_behavior="indent",
                    )
                    with Horizontal(id="editor-toolbar"):
                        yield Button("▶ Ejecutar  F5",  id="run-btn")
                        yield Button("✕ Limpiar",       id="clear-btn")
                        yield Button("❓ Ayuda  F1",    id="help-btn")
                        yield Static("LIMIT 500 auto-aplicado", id="limit-lbl")
                with Vertical(id="results-area"):
                    with TabbedContent(id="results-tabs"):
                        with TabPane("📊 Resultados", id="tab-results"):
                            yield DataTable(id="result-table",
                                            zebra_stripes=True, cursor_type="row")
                        with TabPane("📋 Mensajes", id="tab-messages"):
                            yield Static("", id="messages-log")
        with Horizontal(id="status-bar"):
            yield Static("", id="status-msg")
            yield Static("", id="row-count")
        yield LoadingIndicator(id="loading")

    def on_mount(self):
        self._editor.focus()
        self._reload_databases()

    @property
    def _editor(self) -> TextArea:
        return self.query_one("#sql-editor", TextArea)

    @property
    def _tree(self) -> SchemaTree:
        return self.query_one("#db-tree", SchemaTree)

    # ── Watchers ────────────────────────────
    def watch_status_msg(self, v): self.query_one("#status-msg", Static).update(v)
    def watch_row_count(self, v):  self.query_one("#row-count", Static).update(v)
    def watch_active_db(self, v):
        self.query_one("#db-label", Static).update(f"DB: {v}" if v else "")

    # ── Acciones (teclado / botones) ────────
    def action_run_query(self):
        sel = self._editor.selected_text
        sql = sel.strip() if sel.strip() else self._editor.text.strip()
        if sql: self._execute_sql(sql)

    def action_reload_dbs(self):   self._reload_databases()
    def action_show_help(self):    self.app.push_screen(HelpScreen())
    def action_clear_editor(self): self._editor.load_text("")
    def action_focus_editor(self): self._editor.focus()
    def action_new_query(self):
        self._editor.load_text("-- Nueva consulta\n")
        self._editor.focus()

    def action_disconnect(self):
        self._connection.disconnect()
        self.dismiss()

    def action_edit_table(self):
        data = self._last_table_node()
        if not data:
            self.status_msg = "⚠️  Selecciona una tabla en el árbol primero."; return
        self.app.push_screen(TableEditorScreen(self._schema, data["db"], data["table"]))

    @on(Button.Pressed, "#run-btn")
    def _run(self):    self.action_run_query()

    @on(Button.Pressed, "#clear-btn")
    def _clear(self):  self.action_clear_editor()

    @on(Button.Pressed, "#help-btn")
    def _help(self):   self.action_show_help()

    @on(Button.Pressed, "#btn-reload")
    def _reload(self): self.action_reload_dbs()

    # ── Árbol ────────────────────────────────
    @on(Tree.NodeExpanded, "#db-tree")
    def _expanded(self, event: Tree.NodeExpanded):
        node = event.node
        if not node.data: return
        t = node.data.get("type")
        if t == "db":
            self._load_tables(node, node.data["name"])
        elif t == "table":
            self._load_tree_columns(node, node.data["db"], node.data["table"])

    @on(Tree.NodeSelected, "#db-tree")
    def _selected(self, event: Tree.NodeSelected):
        self._last_node = event.node
        node = event.node
        if not node.data: return
        t = node.data.get("type")
        if t == "db":
            self._use_db(node.data["name"])
        elif t == "table":
            db, table = node.data["db"], node.data["table"]
            self._use_db(db)
            sql = self._queries.table_preview_sql(db, table)
            self._editor.load_text(sql)
            self._execute_sql(sql)
            self.status_msg = f"Tabla: {db}.{table}  —  E para editar estructura"

    def _last_table_node(self) -> dict | None:
        """Data del último nodo tabla seleccionado."""
        if self._last_node and self._last_node.data:
            d = self._last_node.data
            if d.get("type") == "table":
                return d
        return None

    # ── Trabajo en segundo plano ─────────────
    @work(thread=True)
    def _reload_databases(self):
        try:
            dbs = self._schema.list_databases()
            self.app.call_from_thread(self._tree.populate, dbs)
            self.app.call_from_thread(
                setattr, self, "status_msg", "✅ Bases de datos recargadas"
            )
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _load_tables(self, node: TreeNode, db: str):
        try:
            tables = self._schema.list_tables(db)
            self.app.call_from_thread(SchemaTree.fill_tables, node, db, tables)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _load_tree_columns(self, node: TreeNode, db: str, table: str):
        try:
            cols = self._schema.list_columns(db, table)
            self.app.call_from_thread(SchemaTree.fill_columns, node, cols)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _use_db(self, db: str):
        try:
            self._connection.use_database(db)
            self.app.call_from_thread(setattr, self, "active_db", db)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _execute_sql(self, raw: str):
        self.app.call_from_thread(self.set_loading, True)
        try:
            summary = self._queries.execute_and_summarize(raw)
        except Exception as e:
            self.app.call_from_thread(self.set_loading, False)
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")
            return
        self.app.call_from_thread(self.set_loading, False)
        self.app.call_from_thread(self.show_results, summary)

    # ── Pintado de resultados ────────────────
    def show_results(self, summary: ExecutionSummary):
        dt = self.query_one("#result-table", DataTable)
        dt.clear(columns=True)
        tabs = self.query_one("#results-tabs", TabbedContent)
        if summary.columns and summary.rows is not None:
            for c in summary.columns: dt.add_column(c, key=c)
            for r in summary.rows:
                dt.add_row(*[format_cell(v) for v in r])
            self.row_count = f"Filas: {len(summary.rows)}"
            tabs.active = "tab-results"
        else:
            self.row_count = ""
            tabs.active = "tab-messages"
        self.status_msg = summary.messages[-1] if summary.messages else "OK"
        self._msg_log.extend(summary.messages)
        self._refresh_log()

    def set_loading(self, visible: bool):
        ov = self.query_one("#loading")
        if visible:
            ov.add_class("visible"); self.status_msg = "Ejecutando…"
        else:
            ov.remove_class("visible")

    def add_to_log(self, msg: str):
        self._msg_log.append(msg)
        self._refresh_log()
        self.status_msg = msg

    def _refresh_log(self):
        self.query_one("#messages-log", Static).update(
            "\n".join(self._msg_log[-MESSAGE_LOG_SIZE:])
        )
