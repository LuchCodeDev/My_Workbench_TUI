"""
column_edit.py — Formulario para crear o editar una columna.
Se cierra devolviendo (ColumnInfo, nombre_original) o None si se cancela.
nombre_original es None cuando la columna es nueva.
"""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Input, Label, Select, Static

from workbench_tui.config import COLUMN_TYPES
from workbench_tui.data import ColumnInfo

ColumnEditResult = tuple[ColumnInfo, "str | None"]


class ColumnEditScreen(ModalScreen["ColumnEditResult | None"]):

    CSS_PATH = "../styles/column_edit.tcss"

    def __init__(self, col: ColumnInfo | None = None):
        super().__init__()
        self._col = col   # None → nueva columna

    def compose(self) -> ComposeResult:
        c    = self._col
        mode = "✏️  Editar columna" if c else "➕  Nueva columna"
        base = c.type    if c else "VARCHAR"
        if base not in COLUMN_TYPES: base = "VARCHAR"

        with Container(id="col-box"):
            yield Static(mode, id="col-title")
            yield Label("Nombre de la columna",                             classes="lbl")
            yield Input(value=c.name    if c else "",  placeholder="col",   id="inp-name")
            yield Label("Tipo de dato",                                     classes="lbl")
            yield Select(options=[(t, t) for t in COLUMN_TYPES],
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
        name = self.query_one("#inp-name", Input).value.strip()
        if not name:
            self.query_one("#col-error", Static).update("El nombre no puede estar vacío.")
            return
        sel = self.query_one("#inp-type", Select)
        col = ColumnInfo(
            name=name,
            type=str(sel.value) if sel.value else "VARCHAR",
            length=self.query_one("#inp-length", Input).value.strip(),
            nullable=self.query_one("#chk-null", Checkbox).value,
            pk=self.query_one("#chk-pk", Checkbox).value,
            ai=self.query_one("#chk-ai", Checkbox).value,
            default=self.query_one("#inp-default", Input).value.strip(),
            extra="",
        )
        orig = self._col.name if self._col else None
        self.dismiss((col, orig))

    @on(Button.Pressed, "#btn-ccancel")
    def cancel(self): self.dismiss(None)
