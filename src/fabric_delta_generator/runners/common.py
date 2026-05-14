"""
Shared runner utilities.

These helpers are used by the table-specific runner files.
They keep Phase 2/3 runners consistent without changing generator logic.
"""

from __future__ import annotations

import argparse
import datetime
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from fabric_delta_generator.config import TableConfig, load_config
from fabric_delta_generator.db.sql_connector import DatabaseConnector


@dataclass(frozen=True)
class RunnerConfig:
    """Base configuration used by table-specific runners."""

    server: str
    database: str
    driver: str = "ODBC Driver 17 for SQL Server"
    trusted_connection: bool = True
    source_schema: str = "DataGeneration"
    stream_schema: str = "Stream"
    config_table: str = "Configuration"
    start_days_ago: int = 2
    chunk_size: int = 100
    faker_locale: str = "en_GB"
    tables: dict[str, TableConfig] = field(default_factory=dict)
    external: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def start_time(self) -> datetime.datetime:
        return datetime.datetime.now() - datetime.timedelta(days=self.start_days_ago)

    def source_table(self, table_key: str, default: str) -> str:
        table = self.tables.get(table_key)
        if table and table.source_table:
            return table.source_table
        return default

    def stream_table(self, table_key: str, default: str) -> str:
        table = self.tables.get(table_key)
        if table and table.stream_table:
            return table.stream_table
        return default

    def table_enabled(self, table_key: str) -> bool:
        table = self.tables.get(table_key)
        if table is None:
            return True
        return table.enabled


def add_common_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add common command-line arguments to a runner parser."""

    parser.add_argument(
        "--config",
        default=None,
        help="Path to TOML config file, for example config/local.toml.",
    )

    parser.add_argument(
        "--server",
        required=False,
        default=None,
        help="SQL Server name or address. Overrides config file value if provided.",
    )

    parser.add_argument(
        "--database",
        required=False,
        default=None,
        help="SQL Server database name. Overrides config file value if provided.",
    )

    parser.add_argument(
        "--source-schema",
        default=None,
        help="Schema containing the source/base tables and configuration table.",
    )

    parser.add_argument(
        "--stream-schema",
        default=None,
        help="Schema containing the stream tables.",
    )

    parser.add_argument(
        "--start-days-ago",
        type=int,
        default=None,
        help="Number of days before now to use as the delta start time.",
    )

    return parser


def config_from_args(args: argparse.Namespace) -> RunnerConfig:
    """
    Build RunnerConfig from command-line arguments and optional TOML config.

    Command-line arguments override config file values.
    """

    app_config = load_config(args.config) if args.config else None

    server = args.server or (
        app_config.connection.server if app_config is not None else None
    )
    database = args.database or (
        app_config.connection.database if app_config is not None else None
    )

    if not server or not database:
        raise ValueError(
            "Missing connection settings. Provide either "
            "--server and --database, or use --config config/local.toml."
        )

    driver = (
        app_config.connection.driver
        if app_config is not None
        else "ODBC Driver 17 for SQL Server"
    )

    trusted_connection = (
        app_config.connection.trusted_connection if app_config is not None else True
    )

    source_schema = args.source_schema or (
        app_config.schemas.source_schema if app_config is not None else "DataGeneration"
    )

    stream_schema = args.stream_schema or (
        app_config.schemas.stream_schema if app_config is not None else "Stream"
    )

    start_days_ago = (
        args.start_days_ago
        if args.start_days_ago is not None
        else app_config.run.start_days_ago
        if app_config is not None
        else 2
    )

    chunk_size = app_config.run.chunk_size if app_config is not None else 100
    faker_locale = app_config.run.faker_locale if app_config is not None else "en_GB"
    tables = app_config.tables if app_config is not None else {}
    external = app_config.external if app_config is not None else {}

    return RunnerConfig(
        server=server,
        database=database,
        driver=driver,
        trusted_connection=trusted_connection,
        source_schema=source_schema,
        stream_schema=stream_schema,
        start_days_ago=start_days_ago,
        chunk_size=chunk_size,
        faker_locale=faker_locale,
        tables=tables,
        external=external,
    )


def get_table_parameters(
    connector: DatabaseConnector,
    config: RunnerConfig,
    table_name: str,
) -> tuple[int, int, int]:
    """
    Read insert, update and delete counts for a table from the configuration table.
    """

    query = f"""
        SELECT
            [TableID],
            [TableName],
            [Inserts],
            [Updates],
            [Deletes],
            [Comments]
        FROM [{config.database}].[{config.source_schema}].[{config.config_table}]
        WHERE [TableName] = '{table_name}'
    """

    parameters_df = pd.DataFrame(connector.sql_to_df(query))

    if parameters_df.empty:
        raise ValueError(
            f"No configuration row found for table '{table_name}' "
            f"in [{config.database}].[{config.source_schema}].[{config.config_table}]."
        )

    inserts = int(parameters_df["Inserts"].fillna(0).iat[0])
    updates = int(parameters_df["Updates"].fillna(0).iat[0])
    deletes = int(parameters_df["Deletes"].fillna(0).iat[0])

    return inserts, updates, deletes


def load_table(
    connector: DatabaseConnector,
    config: RunnerConfig,
    table_name: str,
    columns: str = "*",
) -> pd.DataFrame:
    """Load a source/base table from SQL Server."""

    query = f"""
        SELECT {columns}
        FROM [{config.database}].[{config.source_schema}].[{table_name}]
    """

    return pd.DataFrame(connector.sql_to_df(query))


def print_connected_database(connector: DatabaseConnector) -> None:
    """Print the active database for debugging."""

    cursor = connector.connection.cursor()
    try:
        cursor.execute("SELECT DB_NAME()")
        database_name = cursor.fetchone()[0]
        print(f"Connected database: {database_name}")
    finally:
        cursor.close()