"""
schema_tree.py — Árbol lateral Servidor → Bases → Tablas → Columnas.

Cada nodo guarda en `data` un dict con su "type":
  db      → {"type": "db", "name": db}
  table   → {"type": "table", "db": db, "table": t}
  column  → {"type": "column"}
  (y nodos de relleno: loading, empty, cols_stub)
"""

from __future__ import annotations

from textual.widgets import Tree
from textual.widgets.tree import TreeNode

from workbench_tui.data import ColumnInfo


class SchemaTree(Tree):

    def __init__(self, **kwargs):
        super().__init__("Servidor", **kwargs)

    def populate(self, databases: list[str]) -> None:
        self.clear()
        self.root.expand()
        for db in databases:
            n = self.root.add(f"🗄  {db}", data={"type": "db", "name": db})
            n.add_leaf("⏳ Cargando…", data={"type": "loading"})

    @staticmethod
    def fill_tables(node: TreeNode, db: str, tables: list[str]) -> None:
        node.remove_children()
        if not tables:
            node.add_leaf("(vacía)", data={"type": "empty"}); return
        for t in tables:
            tn = node.add(f"📋 {t}", data={"type": "table", "db": db, "table": t})
            tn.add_leaf("▸ columnas", data={"type": "cols_stub"})

    @staticmethod
    def fill_columns(node: TreeNode, cols: list[ColumnInfo]) -> None:
        node.remove_children()
        for c in cols:
            pk = " 🔑" if c.pk else ""
            node.add_leaf(f"  ⬡ {c.name}  [{c.type}]{pk}", data={"type": "column"})
