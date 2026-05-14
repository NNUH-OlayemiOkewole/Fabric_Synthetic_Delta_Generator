"""
SQL Server database connector.

This module intentionally keeps pyodbc as the active connection mechanism
to preserve the current working SQL Server/Fabric test workflow.
"""

from __future__ import annotations

import pandas as pd
import pyodbc


class DatabaseConnector:
    """Create and manage a SQL Server pyodbc connection."""

    def __init__(
        self,
        server: str,
        database: str,
        driver: str = "ODBC Driver 17 for SQL Server",
        trusted_connection: bool = True,
    ):
        self.server = server
        self.database = database
        self.driver = driver
        self.trusted_connection = trusted_connection
        self.connection = self.create_connection()

    def create_connection(self):
        """Create a pyodbc connection to SQL Server."""

        if not self.trusted_connection:
            raise NotImplementedError(
                "Only trusted Windows authentication is currently supported. "
                "SQL authentication can be added later if needed."
            )

        connection_str = (
            f"DRIVER={{{self.driver}}};"
            f"SERVER={self.server};"
            f"DATABASE={self.database};"
            "Trusted_Connection=yes;"
        )

        try:
            conn = pyodbc.connect(connection_str)
            print("Connection successful")
            return conn
        except Exception as exc:
            print(f"Error connecting to database: {exc}")
            raise

    def sql_to_df(self, sql_query: str) -> pd.DataFrame:
        """Execute a SQL query and return the results as a DataFrame."""

        try:
            return pd.read_sql(sql_query, self.connection)
        except Exception as exc:
            print(f"Error executing query: {exc}")
            raise

    def close_connection(self) -> None:
        """Close the active database connection."""

        if self.connection:
            self.connection.close()
            print("Connection closed")