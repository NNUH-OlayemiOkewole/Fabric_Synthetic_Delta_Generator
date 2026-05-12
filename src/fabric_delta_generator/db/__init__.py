"""
Database utilities for fabric_delta_generator.

This module contains database connection helpers used by the package.
"""

from fabric_delta_generator.db.sql_connector import DatabaseConnector

__all__ = [
    "DatabaseConnector",
]