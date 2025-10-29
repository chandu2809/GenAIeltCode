#!/usr/bin/env python3
"""
Snowflake Connector with Key Pair Authentication
Handles connection to Snowflake and DDL retrieval for tables.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import snowflake.connector
from snowflake.connector import DictCursor
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

logger = logging.getLogger(__name__)


class SnowflakeConnector:
    """Manages Snowflake connections with key pair authentication."""

    def __init__(
        self,
        account: str,
        user: str,
        private_key_path: str,
        private_key_passphrase: Optional[str] = None,
        warehouse: Optional[str] = None,
        database: Optional[str] = None,
        schema: Optional[str] = None,
        role: Optional[str] = None
    ):
        """
        Initialize Snowflake connector with key pair authentication.

        Args:
            account: Snowflake account identifier
            user: Snowflake username
            private_key_path: Path to private key file (PEM format)
            private_key_passphrase: Passphrase for encrypted private key (optional)
            warehouse: Default warehouse to use
            database: Default database to use
            schema: Default schema to use
            role: Role to assume
        """
        self.account = account
        self.user = user
        self.private_key_path = private_key_path
        self.private_key_passphrase = private_key_passphrase
        self.warehouse = warehouse
        self.database = database
        self.schema = schema
        self.role = role
        self.connection = None
        self._private_key_bytes = None

    def _load_private_key(self) -> bytes:
        """Load and decode the private key from file."""
        if self._private_key_bytes:
            return self._private_key_bytes

        logger.info(f"Loading private key from: {self.private_key_path}")

        with open(self.private_key_path, "rb") as key_file:
            private_key_data = key_file.read()

        # Parse the private key
        passphrase = None
        if self.private_key_passphrase:
            passphrase = self.private_key_passphrase.encode()

        private_key = serialization.load_pem_private_key(
            private_key_data,
            password=passphrase,
            backend=default_backend()
        )

        # Serialize to DER format for Snowflake
        self._private_key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )

        return self._private_key_bytes

    def connect(self) -> snowflake.connector.SnowflakeConnection:
        """
        Establish connection to Snowflake using key pair authentication.

        Returns:
            Active Snowflake connection
        """
        if self.connection and not self.connection.is_closed():
            return self.connection

        logger.info(f"Connecting to Snowflake account: {self.account}")

        try:
            private_key_bytes = self._load_private_key()

            connection_params = {
                'account': self.account,
                'user': self.user,
                'private_key': private_key_bytes,
            }

            if self.warehouse:
                connection_params['warehouse'] = self.warehouse
            if self.database:
                connection_params['database'] = self.database
            if self.schema:
                connection_params['schema'] = self.schema
            if self.role:
                connection_params['role'] = self.role

            self.connection = snowflake.connector.connect(**connection_params)
            logger.info("Successfully connected to Snowflake")

            return self.connection

        except Exception as e:
            logger.error(f"Failed to connect to Snowflake: {e}")
            raise

    def disconnect(self):
        """Close the Snowflake connection."""
        if self.connection and not self.connection.is_closed():
            self.connection.close()
            logger.info("Disconnected from Snowflake")

    def execute_query(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
        """
        Execute a query and return results as list of dictionaries.

        Args:
            query: SQL query to execute
            params: Optional query parameters

        Returns:
            List of result rows as dictionaries
        """
        if not self.connection or self.connection.is_closed():
            self.connect()

        try:
            cursor = self.connection.cursor(DictCursor)
            cursor.execute(query, params or {})
            results = cursor.fetchall()
            cursor.close()
            return results

        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise

    def get_table_ddl(self, database: str, schema: str, table: str) -> Optional[str]:
        """
        Get DDL for a specific table.

        Args:
            database: Database name
            schema: Schema name
            table: Table name

        Returns:
            DDL string or None if table not found
        """
        query = f"SELECT GET_DDL('TABLE', '{database}.{schema}.{table}') as DDL"

        try:
            results = self.execute_query(query)
            if results and len(results) > 0:
                return results[0]['DDL']
            return None

        except Exception as e:
            logger.warning(f"Could not retrieve DDL for {database}.{schema}.{table}: {e}")
            return None

    def get_table_columns(self, database: str, schema: str, table: str) -> List[Dict[str, Any]]:
        """
        Get column information for a table.

        Args:
            database: Database name
            schema: Schema name
            table: Table name

        Returns:
            List of column information dictionaries
        """
        query = f"""
        SELECT
            COLUMN_NAME,
            DATA_TYPE,
            CHARACTER_MAXIMUM_LENGTH,
            NUMERIC_PRECISION,
            NUMERIC_SCALE,
            IS_NULLABLE,
            COLUMN_DEFAULT,
            ORDINAL_POSITION
        FROM {database}.INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = '{schema}'
          AND TABLE_NAME = '{table}'
        ORDER BY ORDINAL_POSITION
        """

        try:
            return self.execute_query(query)

        except Exception as e:
            logger.error(f"Failed to get columns for {database}.{schema}.{table}: {e}")
            raise

    def table_exists(self, database: str, schema: str, table: str) -> bool:
        """
        Check if a table exists.

        Args:
            database: Database name
            schema: Schema name
            table: Table name

        Returns:
            True if table exists, False otherwise
        """
        query = f"""
        SELECT COUNT(*) as CNT
        FROM {database}.INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = '{schema}'
          AND TABLE_NAME = '{table}'
        """

        try:
            results = self.execute_query(query)
            return results[0]['CNT'] > 0 if results else False

        except Exception as e:
            logger.error(f"Error checking if table exists: {e}")
            return False

    def get_table_primary_keys(self, database: str, schema: str, table: str) -> List[str]:
        """
        Get primary key columns for a table.

        Args:
            database: Database name
            schema: Schema name
            table: Table name

        Returns:
            List of primary key column names
        """
        query = f"""
        SHOW PRIMARY KEYS IN TABLE {database}.{schema}.{table}
        """

        try:
            results = self.execute_query(query)
            return [row['column_name'] for row in results]

        except Exception as e:
            logger.warning(f"Could not retrieve primary keys for {database}.{schema}.{table}: {e}")
            return []

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
