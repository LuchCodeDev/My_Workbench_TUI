"""
table_editor.py — Editor de estructura: lista las columnas de una tabla
y permite agregar / editar / eliminar usando SchemaService.
"""

from __future__ import annotations

from typing import Callable

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Static

from workbench_tui.data import ColumnInfo, QueryResult
from workbench_tui.services import SchemaService
from workbench_tui.ui.screens.column_edit import ColumnEditResult, ColumnEditScreen


class TableEditorScreen(ModalScreen):

    BINDINGS = [Binding("escape", "dismiss", "Cerrar")]
    CSS_PATH = "../styles/table_editor.tcss"

    def __init__(self, schema: SchemaService, db: str, table: str):
        super().__init__()
        self._schema = schema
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
        dt = self.query_one("#te-table", DataTable)
        dt.add_columns("#", "Nombre", "Tipo", "Longitud",
                       "Nulo", "Clave", "Default", "Extra")
        self._reload_columns()

    # ── Pintado ──────────────────────────────

    def load_columns(self, cols: list[ColumnInfo]):
        self._cols = cols
        dt = self.query_one("#te-table", DataTable)
        dt.clear()
        for c in cols:
            dt.add_row(
                str(c.index + 1), c.name, c.type,
                c.length or "—",
                "✓" if c.nullable else "✗",
                "🔑" if c.pk else "—",
                c.default or "NULL",
                c.extra   or "—",
            )

    def set_status(self, msg: str):
        self.query_one("#te-status", Static).update(msg)

    def selected_column(self) -> ColumnInfo | None:
        dt = self.query_one("#te-table", DataTable)
        if dt.cursor_row < 0 or dt.cursor_row >= len(self._cols):
            return None
        return self._cols[dt.cursor_row]

    # ── Botones ──────────────────────────────

    @on(Button.Pressed, "#btn-add-col")
    def add(self):
        self.app.push_screen(ColumnEditScreen(None), self._on_column_saved)

    @on(Button.Pressed, "#btn-edit-col")
    def edit(self):
        col = self.selected_column()
        if not col:
            self.set_status("⚠️  Selecciona una columna primero."); return
        self.app.push_screen(ColumnEditScreen(col), self._on_column_saved)

    @on(Button.Pressed, "#btn-del-col")
    def delete(self):
        col = self.selected_column()
        if not col:
            self.set_status("⚠️  Selecciona una columna primero."); return
        self._apply(lambda: self._schema.drop_column(self.db, self.table, col.name))

    @on(Button.Pressed, "#btn-te-close")
    def close(self): self.dismiss()

    def _on_column_saved(self, result: ColumnEditResult | None):
        if result is None:
            return
        col, original_name = result
        self._apply(lambda: self._schema.save_column(
            self.db, self.table, col, original_name))

    # ── Trabajo en segundo plano ─────────────

    @work(thread=True)
    def _reload_columns(self):
        try:
            cols = self._schema.list_columns_full(self.db, self.table)
            self.app.call_from_thread(self.load_columns, cols)
        except Exception as e:
            self.app.call_from_thread(self.set_status, f"❌ {e}")

    @work(thread=True)
    def _apply(self, operation: Callable[[], QueryResult]):
        try:
            result = operation()
        except Exception as e:
            self.app.call_from_thread(self.set_status, f"❌ {e}")
            return
        self.app.call_from_thread(self.set_status, result.message)
        if result.success:
            self.app.call_from_thread(self._reload_columns)
