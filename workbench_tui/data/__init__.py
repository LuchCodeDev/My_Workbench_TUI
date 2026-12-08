"""
Capa de datos: conexión a MySQL, consultas y estructuras de datos.
No sabe nada de la interfaz.
"""

from workbench_tui.data.connection import MYSQL_AVAILABLE, MySQLConnection
from workbench_tui.data.models import ColumnInfo, ConnectionParams, QueryResult
from workbench_tui.data.query_repository import QueryRepository
from workbench_tui.data.schema_repository import SchemaRepository

__all__ = [
    "MYSQL_AVAILABLE", "MySQLConnection", "ColumnInfo", "ConnectionParams",
    "QueryResult", "QueryRepository", "SchemaRepository",
]
