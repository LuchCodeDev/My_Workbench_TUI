"""help.py — Ventana de atajos de teclado."""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Static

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


class HelpScreen(ModalScreen):

    BINDINGS = [Binding("escape", "dismiss", "Cerrar")]
    CSS_PATH = "../styles/help.tcss"

    def compose(self) -> ComposeResult:
        with Container(id="help-box"):
            yield Static("❓  MySQLTUI — Atajos de teclado", id="help-title")
            for key, desc in SHORTCUTS:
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
