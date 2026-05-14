"""
Configuration loading for fabric_delta_generator.

Loads TOML configuration files, expands environment variables,
and exposes typed configuration objects for the runners.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from dotenv import load_dotenv


_UNRESOLVED_ENV_PATTERN = re.compile(r"\$\{[^}]+\}")


@dataclass(frozen=True)
class ConnectionConfig:
    server: str
    database: str
    driver: str = "ODBC Driver 17 for SQL Server"
    trusted_connection: bool = True


@dataclass(frozen=True)
class SchemaConfig:
    source_schema: str = "DataGeneration"
    stream_schema: str = "Stream"


@dataclass(frozen=True)
class RunConfig:
    start_days_ago: int = 2
    chunk_size: int = 100
    faker_locale: str = "en_GB"


@dataclass(frozen=True)
class TableConfig:
    enabled: bool = True
    source_table: str = ""
    stream_table: str = ""


@dataclass(frozen=True)
class AppConfig:
    connection: ConnectionConfig
    schemas: SchemaConfig = field(default_factory=SchemaConfig)
    run: RunConfig = field(default_factory=RunConfig)
    tables: dict[str, TableConfig] = field(default_factory=dict)
    external: dict[str, dict[str, Any]] = field(default_factory=dict)

    def get_table(self, key: str) -> TableConfig:
        if key not in self.tables:
            raise KeyError(f"No table configuration found for key '{key}'.")
        return self.tables[key]


def _expand_env_vars(value: Any) -> Any:
    if isinstance(value, str):
        return os.path.expandvars(value)

    if isinstance(value, dict):
        return {key: _expand_env_vars(item) for key, item in value.items()}

    if isinstance(value, list):
        return [_expand_env_vars(item) for item in value]

    return value


def _require_resolved_value(name: str, value: str) -> None:
    if value is None or str(value).strip() == "":
        raise ValueError(f"Missing required configuration value: {name}")

    if _UNRESOLVED_ENV_PATTERN.search(str(value)):
        raise ValueError(
            f"Unresolved environment variable in configuration value '{name}': "
            f"{value}. Check your .env file or OS environment variables."
        )


def load_config(config_path: str | Path = "config/local.toml") -> AppConfig:
    """
    Load application configuration from a TOML file.

    Also loads a local .env file where available.
    """

    load_dotenv()

    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {path}. "
            "Create config/local.toml from config/config.example.toml."
        )

    with path.open("rb") as file:
        raw_config = tomllib.load(file)

    raw_config = _expand_env_vars(raw_config)

    connection_raw = raw_config.get("connection", {})
    schemas_raw = raw_config.get("schemas", {})
    run_raw = raw_config.get("run", {})
    tables_raw = raw_config.get("tables", {})
    external_raw = raw_config.get("external", {})

    connection = ConnectionConfig(
        server=connection_raw.get("server", ""),
        database=connection_raw.get("database", ""),
        driver=connection_raw.get("driver", "ODBC Driver 17 for SQL Server"),
        trusted_connection=bool(connection_raw.get("trusted_connection", True)),
    )

    _require_resolved_value("connection.server", connection.server)
    _require_resolved_value("connection.database", connection.database)

    schemas = SchemaConfig(
        source_schema=schemas_raw.get("source_schema", "DataGeneration"),
        stream_schema=schemas_raw.get("stream_schema", "Stream"),
    )

    run = RunConfig(
        start_days_ago=int(run_raw.get("start_days_ago", 2)),
        chunk_size=int(run_raw.get("chunk_size", 100)),
        faker_locale=run_raw.get("faker_locale", "en_GB"),
    )

    tables = {
        table_key: TableConfig(
            enabled=bool(table_value.get("enabled", True)),
            source_table=table_value.get("source_table", ""),
            stream_table=table_value.get("stream_table", ""),
        )
        for table_key, table_value in tables_raw.items()
    }

    return AppConfig(
        connection=connection,
        schemas=schemas,
        run=run,
        tables=tables,
        external=external_raw,
    )