"""
Shared runner utilities.

These helpers are used by the table-specific runner files.
They keep Phase 2 runners consistent without changing generator logic.
"""

from __future__ import annotations

import argparse
import datetime
from dataclasses import dataclass

import pandas as pd

from fabric_delta_generator.db.sql_connector import DatabaseConnector


@dataclass(frozen=True)
class RunnerConfig:
    """Base configuration used by table-specific runners."""

    server: str
    database: str
    source_schema: str = "DataGeneration"
    stream_schema: str = "Stream"
    config_table: str = "Configuration"
    start_days_ago: int = 2

    @property
    def start_time(self) -> datetime.datetime:
        return datetime.datetime.now() - datetime.timedelta(days=self.start_days_ago)


def add_common_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add common command-line arguments to a runner parser."""

    parser.add_argument(
        "--server",
        required=True,
        help="SQL Server name or address.",
    )

    parser.add_argument(
        "--database",
        required=True,
        help="SQL Server database name.",
    )

    parser.add_argument(
        "--source-schema",
        default="DataGeneration",
        help="Schema containing the source/base tables and configuration table.",
    )

    parser.add_argument(
        "--stream-schema",
        default="Stream",
        help="Schema containing the stream tables.",
    )

    parser.add_argument(
        "--start-days-ago",
        type=int,
        default=2,
        help="Number of days before now to use as the delta start time.",
    )

    return parser


def config_from_args(args: argparse.Namespace) -> RunnerConfig:
    """Build RunnerConfig from parsed command-line arguments."""

    return RunnerConfig(
        server=args.server,
        database=args.database,
        source_schema=args.source_schema,
        stream_schema=args.stream_schema,
        start_days_ago=args.start_days_ago,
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