"""
controller.py / mysql_tui.py — Controlador + punto de entrada
Orquesta Model ↔ View sin que ninguno de los dos se conozca.
"""

from __future__ import annotations
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets.tree import TreeNode

from model import DatabaseModel, ColumnInfo, QueryResult
from view import (
    ConnectionView, HelpView, MainView,
    TableEditorView, ColumnEditView,
)


# ══════════════════════════════════════════════════════════════
#  CONTROLADOR PRINCIPAL
# Escucha los mensajes de la Vista y llama al Modelo.
# ══════════════════════════════════════════════════════════════
class MainController(MainView):
    """
    Hereda de MainView (para vivir como Screen de Textual),
    pero su responsabilidad es solo coordinar Model → View.
    """

    def __init__(self, model: DatabaseModel, user: str, host: str):
        super().__init__(user=user, host=host)
        self._model = model
        self._editor_db:    str = ""
        self._editor_table: str = ""

    # ── Al montar: cargar las BDs ──────────────
    def on_mount(self):
        super().on_mount()
        self._reload_databases()

    # ════════════════════════════════════════════
    #  Mensajes de la Vista → acción del Controlador
    # ════════════════════════════════════════════

    @on(MainView.ReloadRequested)
    def on_reload(self, _): self._reload_databases()

    @on(MainView.DisconnectRequested)
    def on_disconnect(self, _):
        self._model.disconnect()
        self.app.push_screen(ConnectionView())

    @on(MainView.HelpRequested)
    def on_help(self, _): self.app.push_screen(HelpView())

    @on(MainView.RunQuery)
    def on_run_query(self, event: MainView.RunQuery):
        self._execute_sql(event.sql)

    @on(MainView.TreeDbSelected)
    def on_db_selected(self, event: MainView.TreeDbSelected):
        self._use_db(event.db)

    @on(MainView.TreeTableSelected)
    def on_table_selected(self, event: MainView.TreeTableSelected):
        self._use_db(event.db)
        sql = f"SELECT * FROM `{event.db}`.`{event.table}` LIMIT 200;"
        self.set_editor_text(sql)
        self._execute_sql(sql)
        self.status_msg = (
            f"Tabla: {event.db}.{event.table}  —  E para editar estructura"
        )

    @on(MainView.TreeDbExpanded)
    def on_db_expanded(self, event: MainView.TreeDbExpanded):
        self._load_tables(event.node, event.db)

    @on(MainView.TreeTableExpanded)
    def on_table_expanded(self, event: MainView.TreeTableExpanded):
        self._load_tree_columns(event.node, event.db, event.table)

    @on(MainView.EditTableRequested)
    def on_edit_table(self, _):
        data = self.get_last_table_node()
        if not data:
            self.status_msg = "⚠️  Selecciona una tabla en el árbol primero."; return
        db, tbl = data["db"], data["table"]
        self._open_table_editor(db, tbl)

    # ════════════════════════════════════════════
    #  Modelo — operaciones en hilo de fondo
    # ════════════════════════════════════════════

    @work(thread=True)
    def _reload_databases(self):
        try:
            dbs = self._model.list_databases()
            self.app.call_from_thread(self.populate_tree, dbs)
            self.app.call_from_thread(
                setattr, self, "status_msg", "✅ Bases de datos recargadas"
            )
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _load_tables(self, node: TreeNode, db: str):
        try:
            tables = self._model.list_tables(db)
            self.app.call_from_thread(self.fill_tables, node, db, tables)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _load_tree_columns(self, node: TreeNode, db: str, table: str):
        try:
            cols = self._model.list_columns(db, table)
            self.app.call_from_thread(self.fill_columns, node, cols)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _use_db(self, db: str):
        try:
            self._model.set_database(db)
            self.app.call_from_thread(setattr, self, "active_db", db)
        except Exception as e:
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")

    @work(thread=True)
    def _execute_sql(self, raw: str):
        self.app.call_from_thread(self.set_loading, True)
        try:
            results = self._model.execute_query(raw)
        except Exception as e:
            self.app.call_from_thread(self.set_loading, False)
            self.app.call_from_thread(self.add_to_log, f"❌ {e}")
            return

        self.app.call_from_thread(self.set_loading, False)

        # Mostrar el último SELECT encontrado; todos los mensajes al log
        last_select = None
        msgs: list[str] = []
        for r in results:
            msgs.append(r.message)
            if r.columns:
                last_select = r

        if last_select:
            self.app.call_from_thread(
                self.show_results, last_select.columns, last_select.rows, msgs
            )
        else:
            self.app.call_from_thread(
                self.show_results, [], None, msgs
            )

    # ════════════════════════════════════════════
    #  Editor de estructura de tabla
    # ════════════════════════════════════════════

    def _open_table_editor(self, db: str, table: str):
        self._editor_db    = db
        self._editor_table = table
        editor = TableEditorView(db, table)
        self.app.push_screen(editor)
        self._load_editor_columns(editor)

    @work(thread=True)
    def _load_editor_columns(self, editor: TableEditorView):
        try:
            cols = self._model.list_columns_full(
                self._editor_db, self._editor_table
            )
            self.app.call_from_thread(editor.load_columns, cols)
        except Exception as e:
            self.app.call_from_thread(editor.set_status, f"❌ {e}")

    # ── Mensajes del editor de tabla ──────────

    @on(TableEditorView.AddColumn)
    def on_add_col(self, _):
        self.app.push_screen(ColumnEditView(None))

    @on(TableEditorView.EditColumn)
    def on_edit_col(self, event: TableEditorView.EditColumn):
        self.app.push_screen(ColumnEditView(event.col))

    @on(TableEditorView.DeleteColumn)
    def on_del_col(self, event: TableEditorView.DeleteColumn):
        self._apply_alter(
            lambda: self._model.alter_drop_column(
                self._editor_db, self._editor_table, event.col.name
            )
        )

    @on(ColumnEditView.ColumnSaved)
    def on_col_saved(self, event: ColumnEditView.ColumnSaved):
        if event.original_name is None:
            # Nueva columna
            self._apply_alter(
                lambda col=event.col: self._model.alter_add_column(
                    self._editor_db, self._editor_table, col
                )
            )
        else:
            # Modificar existente
            orig = event.original_name
            self._apply_alter(
                lambda col=event.col, o=orig: self._model.alter_modify_column(
                    self._editor_db, self._editor_table, o, col
                )
            )

    @work(thread=True)
    def _apply_alter(self, operation):
        try:
            result: QueryResult = operation()
            if result.success:
                self.app.call_from_thread(self._refresh_editor, "✅ " + result.message)
            else:
                self.app.call_from_thread(self._set_editor_status, result.message)
        except Exception as e:
            self.app.call_from_thread(self._set_editor_status, f"❌ {e}")

    def _refresh_editor(self, status_msg: str):
        """Recarga las columnas en el editor abierto."""
        try:
            editor: TableEditorView = self.app.screen
            if isinstance(editor, TableEditorView):
                editor.set_status(status_msg)
                self._load_editor_columns(editor)
        except Exception:
            pass

    def _set_editor_status(self, msg: str):
        try:
            editor = self.app.screen
            if isinstance(editor, TableEditorView):
                editor.set_status(msg)
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
#  CONTROLADOR DE CONEXIÓN
# ══════════════════════════════════════════════════════════════
class ConnectionController(ConnectionView):
    """
    Extiende ConnectionView para manejar la lógica de conexión.
    """

    class Connected(ConnectionView.ConnectRequested):
        """Reusamos el mensaje, el App lo intercepta."""
        pass

    def __init__(self, model: DatabaseModel):
        super().__init__()
        self._model = model

    @on(ConnectionView.ConnectRequested)
    def on_connect_requested(self, event: ConnectionView.ConnectRequested):
        self._try_connect(
            event.host, event.port, event.user,
            event.password, event.database,
        )

    @work(thread=True)
    def _try_connect(self, host, port, user, pwd, db):
        try:
            self._model.connect(host, port, user, pwd, db)
            cfg = dict(host=host, user=user)
            self.app.call_from_thread(self.app.on_connected, cfg)
        except Exception as e:
            self.app.call_from_thread(self.show_error, str(e))


# ══════════════════════════════════════════════════════════════
#  APP — punto de entrada
# ══════════════════════════════════════════════════════════════
class MySQLTUI(App):
    TITLE    = "MySQLTUI — MVC"
    CSS      = "Screen { background: #1a1a2e; }"
    BINDINGS = [Binding("ctrl+q", "quit", "Salir")]

    def __init__(self):
        super().__init__()
        self._model = DatabaseModel()

    def on_mount(self):
        self.push_screen(ConnectionController(self._model))

    def on_connected(self, cfg: dict):
        """Llamado por ConnectionController cuando la conexión es exitosa."""
        self.pop_screen()
        controller = MainController(
            model=self._model,
            user=cfg.get("user", "root"),
            host=cfg.get("host", "localhost"),
        )
        self.push_screen(controller)


# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    from model import MYSQL_AVAILABLE
    if not MYSQL_AVAILABLE:
        print("⚠️  Instala las dependencias:")
        print("   pip install textual mysql-connector-python")
    else:
        MySQLTUI().run()
