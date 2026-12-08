"""
settings.py — Valores por defecto y constantes compartidas.
Cambia aquí los valores en lugar de buscarlos por todo el código.
"""

# ── Aplicación ────────────────────────────────
APP_TITLE = "MySQLTUI — MVC"
APP_CSS = "Screen { background: #1a1a2e; }"

# ── Conexión (valores iniciales del formulario) ──
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 3306
DEFAULT_USER = "root"

# ── Consultas y resultados ────────────────────
TABLE_PREVIEW_LIMIT = 200   # filas al abrir una tabla desde el árbol
MESSAGE_LOG_SIZE = 200      # mensajes visibles en la pestaña "Mensajes"

# ── Editor de estructura ──────────────────────
COLUMN_TYPES = [
    "INT", "BIGINT", "SMALLINT", "TINYINT",
    "FLOAT", "DOUBLE", "DECIMAL",
    "VARCHAR", "CHAR", "TEXT", "MEDIUMTEXT", "LONGTEXT",
    "DATE", "DATETIME", "TIMESTAMP", "TIME",
    "BOOLEAN", "BLOB", "JSON",
]
