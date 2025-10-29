#!/usr/bin/env python3
"""
Excel Mapping Parser
Parses Excel mapping documents to extract source-to-target table mappings.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
import openpyxl

logger = logging.getLogger(__name__)


class ColumnMapping:
    """Represents a single column mapping from source to target."""

    def __init__(
        self,
        target_column: str,
        source_table: str,
        source_column: str,
        transformation: Optional[str] = None,
        data_type: Optional[str] = None,
        is_key: bool = False,
        is_nullable: bool = True
    ):
        """
        Initialize a column mapping.

        Args:
            target_column: Target column name
            source_table: Source table name
            source_column: Source column name
            transformation: Optional transformation logic
            data_type: Target data type
            is_key: Whether this is a key column
            is_nullable: Whether this column is nullable
        """
        self.target_column = target_column
        self.source_table = source_table
        self.source_column = source_column
        self.transformation = transformation
        self.data_type = data_type
        self.is_key = is_key
        self.is_nullable = is_nullable

    def __repr__(self):
        return f"ColumnMapping({self.target_column} <- {self.source_table}.{self.source_column})"


class TableMapping:
    """Represents a complete mapping from source tables to a target table."""

    def __init__(
        self,
        target_database: str,
        target_schema: str,
        target_table: str,
        load_type: str = "FULL"
    ):
        """
        Initialize a table mapping.

        Args:
            target_database: Target database name
            target_schema: Target schema name
            target_table: Target table name
            load_type: Type of load (FULL, INCREMENTAL, SCD2, etc.)
        """
        self.target_database = target_database
        self.target_schema = target_schema
        self.target_table = target_table
        self.load_type = load_type
        self.column_mappings: List[ColumnMapping] = []
        self.source_tables: Dict[str, Dict[str, str]] = {}  # table_alias -> {database, schema, table}

    def add_source_table(self, alias: str, database: str, schema: str, table: str):
        """Add a source table to the mapping."""
        self.source_tables[alias] = {
            'database': database,
            'schema': schema,
            'table': table
        }

    def add_column_mapping(self, mapping: ColumnMapping):
        """Add a column mapping."""
        self.column_mappings.append(mapping)

    def get_source_table_full_name(self, alias: str) -> str:
        """Get fully qualified source table name."""
        if alias in self.source_tables:
            src = self.source_tables[alias]
            return f"{src['database']}.{src['schema']}.{src['table']}"
        return alias

    def __repr__(self):
        return (f"TableMapping({self.target_database}.{self.target_schema}.{self.target_table}, "
                f"sources={list(self.source_tables.keys())}, "
                f"columns={len(self.column_mappings)})")


class ExcelMappingParser:
    """Parser for Excel mapping documents."""

    def __init__(self, excel_path: str):
        """
        Initialize the Excel mapping parser.

        Args:
            excel_path: Path to the Excel mapping document
        """
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        self.workbook = openpyxl.load_workbook(self.excel_path, data_only=True)
        logger.info(f"Loaded Excel file: {excel_path}")

    def parse_mapping(self) -> TableMapping:
        """
        Parse the Excel document and extract table mapping.

        This method expects the Excel to have a specific structure:
        - Sheet 1 (or named 'Mapping'): Contains the column mappings
        - Sheet 2 (or named 'Config'): Contains configuration like target table info

        Expected columns in Mapping sheet:
        - Target Column
        - Source Table
        - Source Column
        - Transformation (optional)
        - Data Type (optional)
        - Is Key (optional)
        - Is Nullable (optional)

        Returns:
            TableMapping object
        """
        # Try to find the mapping sheet
        mapping_sheet = None
        config_sheet = None

        for sheet_name in self.workbook.sheetnames:
            sheet_name_lower = sheet_name.lower()
            if 'mapping' in sheet_name_lower or 'column' in sheet_name_lower:
                mapping_sheet = self.workbook[sheet_name]
            elif 'config' in sheet_name_lower or 'target' in sheet_name_lower:
                config_sheet = self.workbook[sheet_name]

        # If not found by name, use first two sheets
        if not mapping_sheet:
            mapping_sheet = self.workbook.worksheets[0]
            logger.info(f"Using first sheet as mapping sheet: {mapping_sheet.title}")

        # Parse configuration if available
        target_config = self._parse_config_sheet(config_sheet) if config_sheet else {}

        # Create table mapping
        table_mapping = TableMapping(
            target_database=target_config.get('target_database', ''),
            target_schema=target_config.get('target_schema', ''),
            target_table=target_config.get('target_table', ''),
            load_type=target_config.get('load_type', 'FULL')
        )

        # Parse source tables from config
        for i, src_table in enumerate(target_config.get('source_tables', [])):
            alias = src_table.get('alias', f'SRC_{i}')
            table_mapping.add_source_table(
                alias=alias,
                database=src_table.get('database', ''),
                schema=src_table.get('schema', ''),
                table=src_table.get('table', '')
            )

        # Parse column mappings
        df = pd.read_excel(self.excel_path, sheet_name=mapping_sheet.title)
        logger.info(f"Found {len(df)} column mappings")

        for _, row in df.iterrows():
            # Skip empty rows
            if pd.isna(row.get('Target Column')) or pd.isna(row.get('Source Column')):
                continue

            column_mapping = ColumnMapping(
                target_column=str(row.get('Target Column', '')).strip(),
                source_table=str(row.get('Source Table', '')).strip(),
                source_column=str(row.get('Source Column', '')).strip(),
                transformation=str(row.get('Transformation', '')) if pd.notna(row.get('Transformation')) else None,
                data_type=str(row.get('Data Type', '')) if pd.notna(row.get('Data Type')) else None,
                is_key=str(row.get('Is Key', '')).upper() in ['Y', 'YES', 'TRUE', '1'],
                is_nullable=str(row.get('Is Nullable', 'Y')).upper() not in ['N', 'NO', 'FALSE', '0']
            )

            table_mapping.add_column_mapping(column_mapping)

        return table_mapping

    def _parse_config_sheet(self, config_sheet) -> Dict[str, Any]:
        """
        Parse the configuration sheet.

        Expected format (key-value pairs):
        | Key                | Value              |
        |--------------------|-------------------|
        | Target Database    | MY_DB             |
        | Target Schema      | MY_SCHEMA         |
        | Target Table       | MY_TABLE          |
        | Load Type          | FULL              |

        Or source tables section:
        | Source Alias | Database  | Schema      | Table       |
        |-------------|-----------|-------------|-------------|
        | SRC1        | SOURCE_DB | SOURCE_SCH  | TABLE1      |
        | SRC2        | SOURCE_DB | SOURCE_SCH  | TABLE2      |

        Returns:
            Dictionary with configuration values
        """
        config = {}

        try:
            df = pd.read_excel(self.excel_path, sheet_name=config_sheet.title)

            # Try key-value format first
            if 'Key' in df.columns and 'Value' in df.columns:
                for _, row in df.iterrows():
                    key = str(row['Key']).strip().lower().replace(' ', '_')
                    value = row['Value']
                    if pd.notna(value):
                        config[key] = str(value).strip()

            # Try source tables format
            if 'Source Alias' in df.columns or 'Source Table' in df.columns:
                source_tables = []
                for _, row in df.iterrows():
                    if pd.notna(row.get('Source Alias')) or pd.notna(row.get('Source Table')):
                        source_tables.append({
                            'alias': str(row.get('Source Alias', row.get('Source Table', ''))).strip(),
                            'database': str(row.get('Database', '')).strip(),
                            'schema': str(row.get('Schema', '')).strip(),
                            'table': str(row.get('Table', row.get('Source Table', ''))).strip()
                        })
                if source_tables:
                    config['source_tables'] = source_tables

        except Exception as e:
            logger.warning(f"Error parsing config sheet: {e}")

        return config

    def get_sheet_names(self) -> List[str]:
        """Get all sheet names in the workbook."""
        return self.workbook.sheetnames

    def close(self):
        """Close the workbook."""
        self.workbook.close()
