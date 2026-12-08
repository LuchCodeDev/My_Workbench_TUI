# My_Workbench_TUI

Workbench de MySQL en la terminal, hecho con [Textual](https://textual.textualize.io/).
Funciona en Windows y Linux.

## Instalar y ejecutar

```bash
pip install -r requirements.txt
python -m workbench_tui
```

También sirve `python workbench_tui/app.py`, o instalarlo con `pip install -e .`
y ejecutar `workbench-tui`.

## Arquitectura

El código está en capas. Cada capa sólo usa la que tiene debajo:

```
ui  ──►  services  ──►  data  ──►  MySQL
 └──────────┴────────────┴──►  config
```

```
workbench_tui/
├── app.py                  Punto de entrada: arma las capas y el flujo de pantallas
├── __main__.py             Permite  python -m workbench_tui
├── config/
│   └── settings.py         Valores por defecto (host, puerto, usuario), límites, tipos de columna
├── data/                   Capa de datos (no sabe nada de la UI)
│   ├── connection.py       MySQLConnection: abre/cierra la conexión
│   ├── models.py           ConnectionParams, ColumnInfo, QueryResult
│   ├── sql.py              Funciones puras que construyen/analizan SQL
│   ├── query_repository.py Ejecuta un statement → QueryResult
│   └── schema_repository.py Lee bases, tablas y columnas
├── services/               Lógica de la aplicación (lo que la UI usa)
│   ├── connection_service.py  Validar formulario, conectar, cambiar de BD
│   ├── query_service.py       Ejecutar bloques de SQL y resumir resultados
│   └── schema_service.py      Explorar el esquema y ALTER TABLE
└── ui/                     Interfaz Textual
    ├── screens/            connection, main, table_editor, column_edit, help
    ├── widgets/            SchemaTree (árbol lateral)
    ├── styles/             Un .tcss por pantalla
    └── formatting.py       Cómo se muestran NULL, BLOB, etc.
```

Dónde va cada cosa nueva:

- **Una consulta nueva a MySQL** → `data/` (repositorio) y un método en el servicio que la use.
- **Una regla o validación** → `services/`.
- **Una pantalla, botón o atajo** → `ui/`; la pantalla llama al servicio dentro de un `@work(thread=True)`.
- **Un valor por defecto o constante** → `config/settings.py`.

## Pruebas

`python -m pytest tests` (o `python tests/test_app.py`) recorre toda la app con un
MySQL simulado: conexión, árbol, consultas, editor de estructura y reconexión.
