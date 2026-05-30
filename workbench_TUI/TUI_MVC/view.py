"""
view.py — Capa de presentación (Textual TUI)
Sólo define cómo se ve la app. No contiene lógica de negocio.
Cada pantalla expone Mensajes que el Controlador escucha.
"""

from __future__ import annotations
from textual import on, events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.screen import ModalScreen, Screen
from textual.widgets import (
    Button, Checkbox, DataTable, Input, Label,
    LoadingIndicator, Select, Static,
    TabbedContent, TabPane, TextArea, Tree,
)
from textual.widgets.tree import TreeNode

from model import ColumnInfo

COMMON_TYPES = [
    "INT", "BIGINT", "SMALLINT", "TINYINT",
    "FLOAT", "DOUBLE", "DECIMAL",
    "VARCHAR", "CHAR", "TEXT", "MEDIUMTEXT", "LONGTEXT",
    "DATE", "DATETIME", "TIMESTAMP", "TIME",
    "BOOLEAN", "BLOB", "JSON",
]


# ══════════════════════════════════════════════════════════════
#  PANTALLA DE CONEXIÓN
# ══════════════════════════════════════════════════════════════
class ConnectionView(ModalScreen):
    """
    Formulario de conexión.
    Emite ConnectRequested cuando el usuario presiona Conectar.
    """

    CSS = """
    ConnectionView { align: center middle; }
    #conn-box {
        background: $surface; border: thick $primary;
        padding: 1 2; width: 60; height: auto;
    }
    #conn-title { text-align: center; text-style: bold; color: $primary; margin-bottom: 1; }
    .lbl { margin-top: 1; color: $text-muted; }
    #btn-row { margin-top: 2; align: center middle; height: 3; }
    #btn-connect { background: $primary; color: $background; border: none; width: 16; margin-right: 2; }
    #btn-cancel  { background: $error;   color: $background; border: none; width: 16; }
    #conn-error  { color: $error; text-align: center; height: 2; margin-top: 1; }
    """

    class ConnectRequested(Message):
        def __init__(self, host, port, user, password, database):
            super().__init__()
            self.host = host; self.port = port
            self.user = user; self.password = password
            self.database = database

    def compose(self) -> ComposeResult:
        with Container(id="conn-box"):
            yield Static("🔌  MySQLTUI — Conectar", id="conn-title")
            yield Label("Host",                     classes="lbl")
            yield Input(value="127.0.0.1",          id="host")
            yield Label("Puerto",                   classes="lbl")
            yield Input(value="3306",               id="port")
            yield Label("Usuario",                  classes="lbl")
            yield Input(value="root",               id="user")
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
        if e.key == "enter": self._emit()

    @on(Button.Pressed, "#btn-connect")
    def pressed_connect(self): self._emit()

    @on(Button.Pressed, "#btn-cancel")
    def pressed_cancel(self): self.app.exit()

    def _emit(self):
        host = self.query_one("#host").value.strip()     or "127.0.0.1"
        port = self.query_one("#port").value.strip()     or "3306"
        user = self.query_one("#user").value.strip()     or "root"
        pwd  = self.query_one("#password").value
        db   = self.query_one("#database").value.strip() or None
        try:
            port = int(port)
        except ValueError:
            self.show_error("El puerto debe ser un número."); return
        self.show_error("")
        self.post_message(self.ConnectRequested(host, port, user, pwd, db))

    def show_error(self, msg: str):
        self.query_one("#conn-error").update(msg)


# ══════════════════════════════════════════════════════════════
#  PANTALLA DE AYUDA
# ══════════════════════════════════════════════════════════════
class HelpView(ModalScreen):

    BINDINGS = [Binding("escape", "dismiss", "Cerrar")]

    CSS = """
    HelpView { align: center middle; }
    #help-box {
        background: $surface; border: thick $accent;
        padding: 1 3; width: 72; height: auto;
    }
    #help-title { text-align: center; text-style: bold; color: $accent; margin-bottom: 1; }
    .sec { color: $primary; text-style: bold; margin-top: 1; }
    .hr  { layout: horizontal; height: 1; }
    .hk  { width: 26; color: $success; text-style: bold; }
    .hd  { width: 1fr; color: $text; }
    #hclose-row { margin-top: 2; align: center middle; height: 3; }
    #btn-hclose { background: $primary; color: $background; border: none; width: 18; }
    """

    SHORTCUTS = [
        ("── Editor SQL ──────────────────────────", None),
        ("F5",                   "Ejecutar consulta (o la selección)"),
        ("Ctrl+N",               "Nueva consulta"),
        ("Ctrl+L",               "Limpiar editor"),
        ("── Árbol lateral ───────────────────────", None),
        ("Ctrl+R  /  ⟳",        "Recargar árbol de bases de datos"),
        ("Enter   (en tabla)",   "Ver datos  SELECT * LIMIT 200"),
        ("E       (en tabla)",   "Abrir editor de estructura"),
        ("── Ventanas ────────────────────────────", None),
        ("F1  /  ?",             "Mostrar esta ayuda"),
        ("Escape",               "Cerrar ventana / volver al editor"),
        ("── Conexión ────────────────────────────", None),
        ("Ctrl+D",               "Desconectar / nueva conexión"),
        ("Ctrl+Q",               "Salir de la aplicación"),
        ("── Editor de estructura ────────────────", None),
        ("E  (nodo tabla)",      "Abre el editor de columnas"),
        ("Botón  ➕",            "Agregar columna nueva"),
        ("Botón  ✏️",            "Editar columna seleccionada"),
        ("Botón  🗑",            "Eliminar columna seleccionada"),
    ]

    def compose(self) -> ComposeResult:
        with Container(id="help-box"):
            yield Static("❓  MySQLTUI — Atajos de teclado", id="help-title")
            for key, desc in self.SHORTCUTS:
                if desc is None:
                    yield Static(key, classes="sec")
                else:
                    with Horizontal(classes="hr"):
                        yield Static(key,  classes="hk")
                        yield Static(desc, classes="hd")
            with Horizontal(id="hclose-row"):
                yield Button("✓ Cerrar  (Esc)", id="btn-hclose")

    @on(Button.Pressed, "#btn-hclose")
    def close(self): self.dismiss()


# ══════════════════════════════════════════════════════════════
#  MODAL EDICIÓN DE COLUMNA
# ══════════════════════════════════════════════════════════════
class ColumnEditView(ModalScreen):
    """
    Formulario para crear o editar una columna.
    Emite ColumnSaved con los datos al confirmar.
    """

    CSS = """
    ColumnEditView { align: center middle; }
    #col-box {
        background: $surface; border: thick $warning;
        padding: 1 2; width: 64; height: auto;
    }
    #col-title { text-align: center; text-style: bold; color: $warning; margin-bottom: 1; }
    .lbl { margin-top: 1; color: $text-muted; }
    #flags { layout: horizontal; height: 3; margin-top: 1; }
    .flbl { width: 20; color: $text-muted; content-align: left middle; }
    #col-btns { margin-top: 2; align: center middle; height: 3; }
    #btn-apply   { background: $success; color: $background; border: none; width: 16; margin-right: 2; }
    #btn-ccancel { background: $error;   color: $background; border: none; width: 16; }
    #col-error   { color: $error; height: 1; margin-top: 1; text-align: center; }
    """

    class ColumnSaved(Message):
        def __init__(self, col: ColumnInfo, original_name: str | None):
            super().__init__()
            self.col           = col
            self.original_name = original_name   # None = columna nueva

    def __init__(self, col: ColumnInfo | None = None):
        super().__init__()
        self._col = col   # None → nueva columna

    def compose(self) -> ComposeResult:
        c    = self._col
        mode = "✏️  Editar columna" if c else "➕  Nueva columna"
        base = c.type    if c else "VARCHAR"
        if base not in COMMON_TYPES: base = "VARCHAR"

        with Container(id="col-box"):
            yield Static(mode, id="col-title")
            yield Label("Nombre de la columna",                             classes="lbl")
            yield Input(value=c.name    if c else "",  placeholder="col",   id="inp-name")
            yield Label("Tipo de dato",                                     classes="lbl")
            yield Select(options=[(t,t) for t in COMMON_TYPES],
                         value=base,                                         id="inp-type")
            yield Label("Longitud / precisión  (ej: 255  o  10,2)",        classes="lbl")
            yield Input(value=c.length  if c else "",  placeholder="255",   id="inp-length")
            yield Label("Valor por defecto  (vacío = sin DEFAULT)",         classes="lbl")
            yield Input(value=c.default if c else "",  placeholder="NULL",  id="inp-default")
            with Horizontal(id="flags"):
                yield Static("Permite NULL",     classes="flbl")
                yield Checkbox("", value=c.nullable if c else True,         id="chk-null")
                yield Static("  Clave primaria", classes="flbl")
                yield Checkbox("", value=c.pk       if c else False,        id="chk-pk")
                yield Static("  Auto Increment", classes="flbl")
                yield Checkbox("", value=c.ai       if c else False,        id="chk-ai")
            yield Static("", id="col-error")
            with Horizontal(id="col-btns"):
                yield Button("✓ Aplicar",  id="btn-apply",   variant="success")
                yield Button("✕ Cancelar", id="btn-ccancel", variant="error")

    @on(Button.Pressed, "#btn-apply")
    def apply(self):
        name    = self.query_one("#inp-name").value.strip()
        length  = self.query_one("#inp-length").value.strip()
        default = self.query_one("#inp-default").value.strip()
        nullable= self.query_one("#chk-null").value
        pk      = self.query_one("#chk-pk").value
        ai      = self.query_one("#chk-ai").value
        sel: Select = self.query_one("#inp-type")
        col_type = str(sel.value) if sel.value else "VARCHAR"

        if not name:
            self.query_one("#col-error").update("El nombre no puede estar vacío."); return

        col = ColumnInfo(
            name=name, type=col_type, length=length,
            nullable=nullable, pk=pk, ai=ai,
            default=default, extra="",
        )
        orig = self._col.name if self._col else None
        self.post_message(self.ColumnSaved(col, orig))
        self.dismiss()

    @on(Button.Pressed, "#btn-ccancel")
    def cancel(self): self.dismiss()


# ══════════════════════════════════════════════════════════════
#  EDITOR DE ESTRUCTURA DE TABLA
# ══════════════════════════════════════════════════════════════
class TableEditorView(ModalScreen):
    """
    Muestra las columnas de una tabla y permite agregar / editar / eliminar.
    Emite mensajes que el Controlador intercepta para llamar al Modelo.
    """

    BINDINGS = [Binding("escape", "dismiss", "Cerrar")]

    CSS = """
    TableEditorView { align: center middle; }
    #te-box {
        background: $surface; border: thick $success;
        padding: 1 2; width: 94; height: 30;
    }
    #te-title { text-align: center; text-style: bold; color: $success; margin-bottom: 1; }
    #te-table { height: 1fr; }
    #te-toolbar { height: 3; layout: horizontal; margin-top: 1; }
    #btn-add-col  { background: $success;          color: $background; border: none; margin-right: 1; width: 20; }
    #btn-edit-col { background: $warning;          color: $background; border: none; margin-right: 1; width: 20; }
    #btn-del-col  { background: $error;            color: $background; border: none; margin-right: 1; width: 22; }
    #btn-te-close { background: $surface-darken-1; border: none;                     width: 14; }
    #te-status    { color: $text-muted; height: 1; margin-top: 1; }
    """

    # Mensajes hacia el Controlador
    class AddColumn(Message):
        pass

    class EditColumn(Message):
        def __init__(self, col: ColumnInfo):
            super().__init__(); self.col = col

    class DeleteColumn(Message):
        def __init__(self, col: ColumnInfo):
            super().__init__(); self.col = col

    def __init__(self, db: str, table: str):
        super().__init__()
        self.db    = db
        self.table = table
        self._cols: list[ColumnInfo] = []

    def compose(self) -> ComposeResult:
        with Container(id="te-box"):
            yield Static(f"✏️  Estructura de  `{self.db}`.`{self.table}`", id="te-title")
            yield DataTable(id="te-table", zebra_stripes=True, cursor_type="row")
            with Horizontal(id="te-toolbar"):
                yield Button("➕ Nueva columna",    id="btn-add-col")
                yield Button("✏️  Editar columna",  id="btn-edit-col")
                yield Button("🗑  Eliminar columna", id="btn-del-col")
                yield Button("✕ Cerrar",            id="btn-te-close")
            yield Static("Selecciona una fila y usa los botones.", id="te-status")

    def on_mount(self):
        dt: DataTable = self.query_one("#te-table")
        dt.add_columns("#", "Nombre", "Tipo", "Longitud",
                       "Nulo", "Clave", "Default", "Extra")

    def load_columns(self, cols: list[ColumnInfo]):
        self._cols = cols
        dt: DataTable = self.query_one("#te-table")
        dt.clear()
        for c in cols:
            pk_icon = ("🔑" if c.pk else "—")
            dt.add_row(
                str(c.index + 1), c.name, c.type,
                c.length or "—",
                "✓" if c.nullable else "✗",
                pk_icon,
                c.default or "NULL",
                c.extra   or "—",
            )

    def set_status(self, msg: str):
        self.query_one("#te-status").update(msg)

    def selected_column(self) -> ColumnInfo | None:
        dt: DataTable = self.query_one("#te-table")
        if dt.cursor_row < 0 or dt.cursor_row >= len(self._cols):
            return None
        return self._cols[dt.cursor_row]

    @on(Button.Pressed, "#btn-add-col")
    def add(self): self.post_message(self.AddColumn())

    @on(Button.Pressed, "#btn-edit-col")
    def edit(self):
        col = self.selected_column()
        if not col:
            self.set_status("⚠️  Selecciona una columna primero."); return
        self.post_message(self.EditColumn(col))

    @on(Button.Pressed, "#btn-del-col")
    def delete(self):
        col = self.selected_column()
        if not col:
            self.set_status("⚠️  Selecciona una columna primero."); return
        self.post_message(self.DeleteColumn(col))

    @on(Button.Pressed, "#btn-te-close")
    def close(self): self.dismiss()


# ══════════════════════════════════════════════════════════════
#  PANTALLA PRINCIPAL
# ══════════════════════════════════════════════════════════════
class MainView(Screen):
    """
    Layout principal: sidebar + editor SQL + resultados.
    Expone métodos para que el Controlador actualice la UI.
    """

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

    CSS = """
    MainView { layout: vertical; }

    #top-bar {
        height: 1; background: $primary;
        color: $background; padding: 0 1; layout: horizontal;
    }
    #conn-info { width: 1fr; color: $background; text-style: bold; }
    #db-label  { color: $background; text-align: right; }

    #main-layout { layout: horizontal; height: 1fr; }

    #sidebar {
        width: 28; min-width: 22; background: $surface;
        border-right: solid $primary-darken-2; layout: vertical;
    }
    #sidebar-header {
        height: 1; background: $primary-darken-2;
        color: $background; layout: horizontal; padding: 0 1;
    }
    #sidebar-title { width: 1fr; text-style: bold; content-align: left middle; }
    #btn-reload {
        width: 4; height: 1; min-width: 4;
        background: $primary-darken-1; color: $background; border: none;
    }
    #db-tree   { height: 1fr; scrollbar-size: 1 1; }
    #tree-hint {
        height: 1; background: $surface-darken-1;
        color: $text-muted; padding: 0 1; text-align: center;
    }

    #work-area { width: 1fr; layout: vertical; }

    #editor-container { height: 12; border-bottom: solid $primary-darken-2; }
    #sql-editor { height: 1fr; border: none; }
    #editor-toolbar {
        height: 1; background: $surface;
        layout: horizontal; padding: 0 1;
    }
    #run-btn   { height:1; min-width:14; background:$success; color:$background; border:none; margin-right:1; }
    #clear-btn { height:1; min-width:10; background:$surface-darken-1; border:none; margin-right:1; }
    #help-btn  { height:1; min-width:12; background:$accent; color:$background; border:none; }
    #limit-lbl { height:1; color:$text-muted; padding:0 1; content-align:center middle; width:1fr; }

    #results-area { height: 1fr; layout: vertical; }
    #results-tabs { height: 1fr; }
    #result-table { height: 1fr; }
    #messages-log { height:1fr; background:$background; color:$text; padding:1 2; overflow-y:auto; }

    #status-bar {
        height: 1; background: $surface-darken-1;
        layout: horizontal; padding: 0 2;
    }
    #status-msg { width:1fr; color:$text-muted; content-align:left middle; }
    #row-count  { color:$success; content-align:right middle; }

    #loading { layer:above; align:center middle; background:$background 70%; display:none; }
    #loading.visible { display:block; }
    """

    # Mensajes hacia el Controlador
    class RunQuery(Message):
        def __init__(self, sql: str):
            super().__init__(); self.sql = sql

    class TreeDbSelected(Message):
        def __init__(self, db: str):
            super().__init__(); self.db = db

    class TreeTableSelected(Message):
        def __init__(self, db: str, table: str):
            super().__init__(); self.db = db; self.table = table

    class TreeTableExpanded(Message):
        def __init__(self, node: TreeNode, db: str, table: str):
            super().__init__()
            self.node = node; self.db = db; self.table = table

    class TreeDbExpanded(Message):
        def __init__(self, node: TreeNode, db: str):
            super().__init__(); self.node = node; self.db = db

    class ReloadRequested(Message):      pass
    class DisconnectRequested(Message):  pass
    class HelpRequested(Message):        pass
    class EditTableRequested(Message):   pass

    # ─────────────────────────────────────────
    status_msg = reactive("Listo")
    row_count  = reactive("")
    active_db  = reactive("")

    def __init__(self, user: str, host: str):
        super().__init__()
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
                yield Tree("Servidor", id="db-tree")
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

    def on_mount(self): self.query_one("#sql-editor").focus()

    # ── Watchers ────────────────────────────
    def watch_status_msg(self, v): self.query_one("#status-msg").update(v)
    def watch_row_count(self, v):  self.query_one("#row-count").update(v)
    def watch_active_db(self, v):
        self.query_one("#db-label").update(f"DB: {v}" if v else "")

    # ── Reenvío de acciones al Controlador ──
    def action_run_query(self):
        ed: TextArea = self.query_one("#sql-editor")
        sel = ed.selected_text
        sql = sel.strip() if sel.strip() else ed.text.strip()
        if sql: self.post_message(self.RunQuery(sql))

    def action_reload_dbs(self):   self.post_message(self.ReloadRequested())
    def action_disconnect(self):   self.post_message(self.DisconnectRequested())
    def action_show_help(self):    self.post_message(self.HelpRequested())
    def action_edit_table(self):   self.post_message(self.EditTableRequested())
    def action_clear_editor(self): self.query_one("#sql-editor").load_text("")
    def action_focus_editor(self): self.query_one("#sql-editor").focus()
    def action_new_query(self):
        self.query_one("#sql-editor").load_text("-- Nueva consulta\n")
        self.query_one("#sql-editor").focus()

    @on(Button.Pressed, "#run-btn")
    def _run(self):   self.action_run_query()

    @on(Button.Pressed, "#clear-btn")
    def _clear(self): self.action_clear_editor()

    @on(Button.Pressed, "#help-btn")
    def _help(self):  self.action_show_help()

    @on(Button.Pressed, "#btn-reload")
    def _reload(self): self.action_reload_dbs()

    # ── Árbol ────────────────────────────────
    @on(Tree.NodeExpanded, "#db-tree")
    def _expanded(self, event: Tree.NodeExpanded):
        node = event.node
        if not node.data: return
        t = node.data.get("type")
        if t == "db":
            self.post_message(self.TreeDbExpanded(node, node.data["name"]))
        elif t == "table":
            self.post_message(self.TreeTableExpanded(
                node, node.data["db"], node.data["table"]))

    @on(Tree.NodeSelected, "#db-tree")
    def _selected(self, event: Tree.NodeSelected):
        self._last_node = event.node
        node = event.node
        if not node.data: return
        t = node.data.get("type")
        if t == "db":
            self.post_message(self.TreeDbSelected(node.data["name"]))
        elif t == "table":
            self.post_message(self.TreeTableSelected(
                node.data["db"], node.data["table"]))

    def get_last_table_node(self) -> dict | None:
        """Retorna data del último nodo tabla seleccionado."""
        if self._last_node and self._last_node.data:
            d = self._last_node.data
            if d.get("type") == "table":
                return d
        return None

    # ── Métodos que el Controlador llama ─────

    def populate_tree(self, databases: list[str]):
        tree: Tree = self.query_one("#db-tree")
        tree.clear()
        tree.root.expand()
        for db in databases:
            n = tree.root.add(f"🗄  {db}", data={"type":"db","name":db})
            n.add_leaf("⏳ Cargando…", data={"type":"loading"})

    def fill_tables(self, node: TreeNode, db: str, tables: list[str]):
        node._children.clear(); node._tree.refresh()
        if not tables:
            node.add_leaf("(vacía)", data={"type":"empty"}); return
        for t in tables:
            tn = node.add(f"📋 {t}", data={"type":"table","db":db,"table":t})
            tn.add_leaf("▸ columnas", data={"type":"cols_stub"})

    def fill_columns(self, node: TreeNode, cols: list):
        node._children.clear(); node._tree.refresh()
        for c in cols:
            pk = " 🔑" if c.pk else ""
            node.add_leaf(
                f"  ⬡ {c.name}  [{c.type}]{pk}",
                data={"type":"column"},
            )

    def set_editor_text(self, sql: str):
        self.query_one("#sql-editor").load_text(sql)

    def show_results(self, columns: list[str], rows: list[tuple], msgs: list[str]):
        dt: DataTable = self.query_one("#result-table")
        dt.clear(columns=True)
        if columns and rows is not None:
            for c in columns: dt.add_column(c, key=c)
            for r in rows:
                dt.add_row(*[self._fmt(v) for v in r])
            self.row_count  = f"Filas: {len(rows)}"
            self.query_one("#results-tabs").active = "tab-results"
        else:
            self.row_count  = ""
            self.query_one("#results-tabs").active = "tab-messages"
        self.status_msg = msgs[-1] if msgs else "OK"
        self._msg_log.extend(msgs)
        self.query_one("#messages-log").update(
            "\n".join(self._msg_log[-200:])
        )

    def set_loading(self, visible: bool):
        ov = self.query_one("#loading")
        if visible:
            ov.add_class("visible"); self.status_msg = "Ejecutando…"
        else:
            ov.remove_class("visible")

    def add_to_log(self, msg: str): # Cambiado de log a add_to_log
        self._msg_log.append(msg)
        self.query_one("#messages-log").update("\n".join(self._msg_log[-200:]))
        self.status_msg = msg

    @staticmethod
    def _fmt(v) -> str:
        if v is None:            return "NULL"
        if isinstance(v, bytes): return f"<BLOB {len(v)}B>"
        return str(v)
