import pyodbc
from sqlalchemy import create_engine
import urllib
import pandas as pd


class DatabaseConnector:
    def __init__(self, server, database):
        self.server = server
        self.database = database
        self.connection = self.create_connection()


    def create_connection(self):
        """Create a SQLAlchemy engine for the database."""
        connection_str = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={self.server};'
            f'DATABASE={self.database};'
            'Trusted_Connection=yes;'
        )

        try:
            params = urllib.parse.quote_plus(connection_str)
            conn = create_engine(
                f"mssql+pyodbc:///?odbc_connect={params}",
                fast_executemany=True
            )
            print("Connection successful")
            return conn

        except Exception as e:
            print(f"Error connecting to database: {e}")
            raise

    def create_connection(self):
        """Create a connection to the database."""
        connection_str = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={self.server};'
            f'DATABASE={self.database};'
            'Trusted_Connection=yes;'
        )
        try:
            conn = pyodbc.connect(connection_str)
            print("Connection successful")
            return conn
        except Exception as e:
            print(f"Error connecting to database: {e}")
            raise

    def sql_to_df(self, sql_query):
        """Execute a SQL query and return the results as a DataFrame."""
        try:
            df = pd.read_sql(sql_query, self.connection)
            return df
        except Exception as e:
            print(f"Error executing query: {e}")
            raise

    def close_connection(self):
        """Close the database connection(s)."""
        if self.connection:
            self.connection.close()
            print("Connection closed")