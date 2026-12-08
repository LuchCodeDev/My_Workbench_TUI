"""models.py — Estructuras de datos que viajan entre capas."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConnectionParams:
    host: str
    port: int
    user: str
    password: str
    database: str | None = None

    def as_connector_kwargs(self) -> dict:
        """Argumentos para mysql.connector.connect()."""
        cfg = dict(host=self.host, port=self.port,
                   user=self.user, password=self.password)
        if self.database:
            cfg["database"] = self.database
        return cfg


@dataclass
class ColumnInfo:
    name:     str
    type:     str          # tipo base  (VARCHAR, INT…)
    length:   str          # longitud o precisión
    nullable: bool
    pk:       bool
    ai:       bool
    default:  str
    extra:    str
    index:    int = 0


@dataclass
class QueryResult:
    columns:  list[str]     = field(default_factory=list)
    rows:     list[tuple]   = field(default_factory=list)
    message:  str           = ""
    success:  bool          = True
    affected: int           = 0
