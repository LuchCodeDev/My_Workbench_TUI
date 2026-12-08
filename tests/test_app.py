"""
Prueba de humo de toda la app con un MySQL simulado (no necesita servidor).
Ejecutar:  python -m pytest tests   o   python tests/test_app.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workbench_tui.app import MySQLTUI
from workbench_tui.data import MySQLConnection
from workbench_tui.ui.screens import (
    ColumnEditScreen, ConnectionScreen, HelpScreen, MainScreen, TableEditorScreen,
)


class FakeCursor:
    def __init__(self, server):
        self.s, self.description, self.rowcount, self._rows = server, None, 0, []

    def execute(self, sql):
        self.s.executed.append(sql)
        u = sql.upper()
        cols = self.s.columns
        if u.startswith("SHOW DATABASES"):
            self._rows = [("tienda",), ("sys",)]
        elif u.startswith("SHOW TABLES"):
            self._rows = [("clientes",)]
        elif u.startswith("SHOW FULL COLUMNS"):
            self._rows = [tuple(c) for c in cols]
        elif u.startswith("SHOW COLUMNS"):
            self._rows = [(c[0], c[1], c[3], c[4], c[5], c[6]) for c in cols]
        elif u.startswith("SELECT"):
            self.description = [("id",), ("nombre",)]
            self._rows = [(1, "Ana"), (2, None), (3, b"xx")]
        elif "ADD COLUMN" in u:
            cols.append(["email", "varchar(100)", "", "YES", "", None, "", "", ""])
        elif "DROP COLUMN" in u:
            cols.pop()
        elif u.startswith("BOOM"):
            raise Exception("1064 sintaxis")

    def fetchall(self): return self._rows
    def close(self): pass


class FakeServer:
    database = None

    def __init__(self):
        self.open = True
        self.executed = []
        self.columns = [
            ["id", "int", None, "NO", "PRI", None, "auto_increment", "", ""],
            ["nombre", "varchar(50)", "utf8", "YES", "", None, "", "", ""],
        ]

    def cursor(self): return FakeCursor(self)
    def commit(self): pass
    def is_connected(self): return self.open
    def close(self): self.open = False


class FakeConnection(MySQLConnection):
    def connect(self, params):
        self.params = params
        self._conn = FakeServer()


async def _settle(pilot, n=8):
    for _ in range(n):
        await pilot.pause()


async def _scenario():
    conn = FakeConnection()
    app = MySQLTUI(connection=conn)
    async with app.run_test(size=(130, 40)) as p:
        await _settle(p)
        assert isinstance(app.screen, ConnectionScreen)

        # Validación de puerto
        app.screen.query_one("#port").value = "abc"
        await p.click("#btn-connect"); await _settle(p)
        assert "puerto" in str(app.screen.query_one("#conn-error").render())

        # Conectar con valores por defecto
        app.screen.query_one("#port").value = ""
        await p.click("#btn-connect"); await _settle(p)
        main = app.screen
        assert isinstance(main, MainScreen)
        assert (conn.params.host, conn.params.port, conn.params.user) == ("127.0.0.1", 3306, "root")
        tree = main.query_one("#db-tree")
        assert [str(n.label) for n in tree.root.children] == ["🗄  tienda", "🗄  sys"]

        # Varias sentencias: la tabla muestra el último SELECT, el estado el último mensaje
        main.query_one("#sql-editor").load_text("SELECT * FROM x; UPDATE y SET a=1; BOOM")
        await p.press("f5"); await _settle(p)
        dt = main.query_one("#result-table")
        assert dt.row_count == 3
        assert dt.get_row_at(1) == ["2", "NULL"] and dt.get_row_at(2) == ["3", "<BLOB 2B>"]
        assert main.status_msg.startswith("❌")

        # Árbol: expandir base y tabla, seleccionar tabla
        db = tree.root.children[0]; db.expand(); await _settle(p)
        tbl = db.children[0]; tbl.expand(); await _settle(p)
        assert str(tbl.children[0].label) == "  ⬡ id  [INT] 🔑"
        tree.select_node(tbl); await _settle(p)
        assert main.query_one("#sql-editor").text == "SELECT * FROM `tienda`.`clientes` LIMIT 200;"
        assert main.active_db == "tienda"

        # Editor de estructura: agregar y eliminar columna
        tree.focus(); await p.press("e"); await _settle(p)
        editor = app.screen
        assert isinstance(editor, TableEditorScreen)
        assert editor.query_one("#te-table").row_count == 2
        await p.click("#btn-add-col"); await _settle(p)
        assert isinstance(app.screen, ColumnEditScreen)
        app.screen.query_one("#inp-name").value = "email"
        app.screen.query_one("#inp-length").value = "100"
        await p.click("#btn-apply"); await _settle(p, 12)
        assert "ALTER TABLE `tienda`.`clientes` ADD COLUMN `email` VARCHAR(100) NULL;" in conn._conn.executed
        assert editor.query_one("#te-table").row_count == 3
        editor.query_one("#te-table").move_cursor(row=2)
        await p.click("#btn-del-col"); await _settle(p, 12)
        assert editor.query_one("#te-table").row_count == 2
        await p.press("escape"); await _settle(p)
        assert app.screen is main

        await p.press("f1"); await _settle(p)
        assert isinstance(app.screen, HelpScreen)
        await p.press("escape"); await _settle(p)

        # Desconectar y volver a conectar
        await p.press("ctrl+d"); await _settle(p)
        assert isinstance(app.screen, ConnectionScreen)
        await p.click("#btn-connect"); await _settle(p)
        assert isinstance(app.screen, MainScreen)
        assert len(app.screen_stack) == 2


def test_full_flow():
    asyncio.run(_scenario())


if __name__ == "__main__":
    test_full_flow()
    print("OK")
