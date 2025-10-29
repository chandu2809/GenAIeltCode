#!/usr/bin/env python3
"""
ELT Code Generator
Generates Snowflake ELT SQL code based on table mappings and DDL information.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from excel_parser import TableMapping, ColumnMapping
from snowflake_connector import SnowflakeConnector

logger = logging.getLogger(__name__)


class ELTCodeGenerator:
    """Generates ELT SQL code for loading data from source to target tables."""

    def __init__(self, snowflake_connector: SnowflakeConnector):
        """
        Initialize the ELT code generator.

        Args:
            snowflake_connector: Active Snowflake connector instance
        """
        self.sf_conn = snowflake_connector

    def generate_elt_code(
        self,
        table_mapping: TableMapping,
        include_ddl: bool = True,
        include_truncate: bool = False,
        add_audit_columns: bool = True
    ) -> str:
        """
        Generate complete ELT SQL code.

        Args:
            table_mapping: Table mapping configuration
            include_ddl: Include target table DDL in output
            include_truncate: Include TRUNCATE statement for FULL loads
            add_audit_columns: Add audit columns to INSERT

        Returns:
            Complete SQL script as string
        """
        sql_parts = []

        # Header comment
        sql_parts.append(self._generate_header(table_mapping))

        # Validate tables exist
        self._validate_tables(table_mapping)

        # Get DDL if requested
        if include_ddl:
            target_ddl = self._get_target_ddl(table_mapping)
            if target_ddl:
                sql_parts.append("\n-- Target Table DDL:")
                sql_parts.append("-- " + "\n-- ".join(target_ddl.split('\n')))

        # Generate the ELT logic based on load type
        if table_mapping.load_type.upper() == 'FULL':
            sql_parts.append(self._generate_full_load(table_mapping, include_truncate, add_audit_columns))
        elif table_mapping.load_type.upper() == 'INCREMENTAL':
            sql_parts.append(self._generate_incremental_load(table_mapping, add_audit_columns))
        elif table_mapping.load_type.upper() == 'MERGE':
            sql_parts.append(self._generate_merge_load(table_mapping, add_audit_columns))
        elif table_mapping.load_type.upper() == 'SCD2':
            sql_parts.append(self._generate_scd2_load(table_mapping, add_audit_columns))
        else:
            # Default to full load
            sql_parts.append(self._generate_full_load(table_mapping, include_truncate, add_audit_columns))

        return '\n\n'.join(sql_parts)

    def _generate_header(self, table_mapping: TableMapping) -> str:
        """Generate header comment for the SQL script."""
        header = f"""/*
 * ELT Script Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
 * Target Table: {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}
 * Load Type: {table_mapping.load_type}
 * Source Tables: {', '.join(table_mapping.source_tables.keys())}
 */"""
        return header

    def _validate_tables(self, table_mapping: TableMapping):
        """Validate that all tables exist in Snowflake."""
        # Check target table
        if not self.sf_conn.table_exists(
            table_mapping.target_database,
            table_mapping.target_schema,
            table_mapping.target_table
        ):
            logger.warning(
                f"Target table does not exist: "
                f"{table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}"
            )

        # Check source tables
        for alias, source in table_mapping.source_tables.items():
            if not self.sf_conn.table_exists(
                source['database'],
                source['schema'],
                source['table']
            ):
                logger.warning(
                    f"Source table {alias} does not exist: "
                    f"{source['database']}.{source['schema']}.{source['table']}"
                )

    def _get_target_ddl(self, table_mapping: TableMapping) -> Optional[str]:
        """Get DDL for the target table."""
        return self.sf_conn.get_table_ddl(
            table_mapping.target_database,
            table_mapping.target_schema,
            table_mapping.target_table
        )

    def _generate_full_load(
        self,
        table_mapping: TableMapping,
        include_truncate: bool,
        add_audit_columns: bool
    ) -> str:
        """Generate SQL for a full load (INSERT or TRUNCATE + INSERT)."""
        sql_parts = []

        # Truncate statement if requested
        if include_truncate:
            sql_parts.append(f"""-- Truncate target table
TRUNCATE TABLE {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table};""")

        # INSERT statement
        sql_parts.append(f"""-- Insert data from source to target
INSERT INTO {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table} (""")

        # Column list
        columns = [f"    {cm.target_column}" for cm in table_mapping.column_mappings]
        if add_audit_columns:
            columns.extend(["    ETL_INSERT_DATE", "    ETL_UPDATE_DATE"])

        sql_parts.append(",\n".join(columns))
        sql_parts.append(")")

        # SELECT statement
        sql_parts.append(self._generate_select_clause(table_mapping, add_audit_columns))

        return "\n".join(sql_parts) + ";"

    def _generate_incremental_load(
        self,
        table_mapping: TableMapping,
        add_audit_columns: bool
    ) -> str:
        """Generate SQL for an incremental load (INSERT only new records)."""
        sql_parts = []

        # Key columns for deduplication
        key_columns = [cm.target_column for cm in table_mapping.column_mappings if cm.is_key]

        if not key_columns:
            logger.warning("No key columns defined for incremental load. Using full load instead.")
            return self._generate_full_load(table_mapping, False, add_audit_columns)

        sql_parts.append(f"""-- Incremental load: Insert only new records
INSERT INTO {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table} (""")

        # Column list
        columns = [f"    {cm.target_column}" for cm in table_mapping.column_mappings]
        if add_audit_columns:
            columns.extend(["    ETL_INSERT_DATE", "    ETL_UPDATE_DATE"])

        sql_parts.append(",\n".join(columns))
        sql_parts.append(")")

        # SELECT with NOT EXISTS
        sql_parts.append(self._generate_select_clause(table_mapping, add_audit_columns, alias="SRC"))

        # WHERE NOT EXISTS clause
        target_ref = f"{table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}"
        where_conditions = [f"TGT.{col} = SRC.{col}" for col in key_columns]

        sql_parts.append(f"""WHERE NOT EXISTS (
    SELECT 1
    FROM {target_ref} TGT
    WHERE {' AND '.join(where_conditions)}
)""")

        return "\n".join(sql_parts) + ";"

    def _generate_merge_load(
        self,
        table_mapping: TableMapping,
        add_audit_columns: bool
    ) -> str:
        """Generate SQL for a MERGE statement (UPDATE + INSERT)."""
        sql_parts = []

        # Key columns for matching
        key_columns = [cm.target_column for cm in table_mapping.column_mappings if cm.is_key]

        if not key_columns:
            logger.warning("No key columns defined for MERGE. Using full load instead.")
            return self._generate_full_load(table_mapping, False, add_audit_columns)

        target_ref = f"{table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}"

        # MERGE statement
        sql_parts.append(f"""-- Merge data from source to target
MERGE INTO {target_ref} TGT
USING (""")

        # Source SELECT
        sql_parts.append(self._generate_select_clause(table_mapping, add_audit_columns, indent=4))
        sql_parts.append(") SRC")

        # ON clause
        on_conditions = [f"TGT.{col} = SRC.{col}" for col in key_columns]
        sql_parts.append(f"ON {' AND '.join(on_conditions)}")

        # WHEN MATCHED - UPDATE
        update_columns = [cm.target_column for cm in table_mapping.column_mappings if not cm.is_key]
        update_sets = [f"        TGT.{col} = SRC.{col}" for col in update_columns]
        if add_audit_columns:
            update_sets.append("        TGT.ETL_UPDATE_DATE = CURRENT_TIMESTAMP()")

        sql_parts.append(f"""WHEN MATCHED THEN
    UPDATE SET
{','.join(update_sets)}""")

        # WHEN NOT MATCHED - INSERT
        all_columns = [cm.target_column for cm in table_mapping.column_mappings]
        if add_audit_columns:
            all_columns.extend(["ETL_INSERT_DATE", "ETL_UPDATE_DATE"])

        insert_columns = ",\n        ".join(all_columns)
        insert_values = ",\n        ".join([f"SRC.{col}" for col in all_columns])

        sql_parts.append(f"""WHEN NOT MATCHED THEN
    INSERT (
        {insert_columns}
    )
    VALUES (
        {insert_values}
    )""")

        return "\n".join(sql_parts) + ";"

    def _generate_scd2_load(
        self,
        table_mapping: TableMapping,
        add_audit_columns: bool
    ) -> str:
        """Generate SQL for SCD Type 2 load (with versioning/history)."""
        # This is a simplified SCD2 implementation
        # In practice, you'd need additional columns like VALID_FROM, VALID_TO, IS_CURRENT

        sql_parts = []
        sql_parts.append("""-- SCD Type 2 Load
-- Note: This assumes target table has SCD2 columns: VALID_FROM, VALID_TO, IS_CURRENT
-- Step 1: Expire changed records""")

        key_columns = [cm.target_column for cm in table_mapping.column_mappings if cm.is_key]

        if not key_columns:
            logger.warning("No key columns defined for SCD2. Using full load instead.")
            return self._generate_full_load(table_mapping, False, add_audit_columns)

        target_ref = f"{table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}"

        # Update existing records (expire them)
        sql_parts.append(f"""
UPDATE {target_ref} TGT
SET
    TGT.IS_CURRENT = FALSE,
    TGT.VALID_TO = CURRENT_TIMESTAMP(),
    TGT.ETL_UPDATE_DATE = CURRENT_TIMESTAMP()
WHERE TGT.IS_CURRENT = TRUE
  AND EXISTS (
    SELECT 1
    FROM (""")

        sql_parts.append(self._generate_select_clause(table_mapping, add_audit_columns, indent=8))
        sql_parts.append("    ) SRC")

        on_conditions = [f"TGT.{col} = SRC.{col}" for col in key_columns]
        sql_parts.append(f"    WHERE {' AND '.join(on_conditions)}")

        # Check if any non-key column changed
        non_key_columns = [cm.target_column for cm in table_mapping.column_mappings if not cm.is_key]
        change_conditions = [f"NVL(TGT.{col}, 'NULL') != NVL(SRC.{col}, 'NULL')" for col in non_key_columns[:5]]  # Check first 5 columns
        sql_parts.append(f"      AND ({' OR '.join(change_conditions)})")
        sql_parts.append(");")

        # Insert new/changed records
        sql_parts.append(f"""
-- Step 2: Insert new and changed records
INSERT INTO {target_ref} (""")

        all_columns = [cm.target_column for cm in table_mapping.column_mappings]
        if add_audit_columns:
            all_columns.extend(["ETL_INSERT_DATE", "ETL_UPDATE_DATE"])
        all_columns.extend(["VALID_FROM", "VALID_TO", "IS_CURRENT"])

        sql_parts.append(",\n    ".join(all_columns))
        sql_parts.append(")")

        sql_parts.append(self._generate_select_clause(table_mapping, add_audit_columns))
        sql_parts.append(",\n    CURRENT_TIMESTAMP() AS VALID_FROM")
        sql_parts.append(",\n    '9999-12-31'::TIMESTAMP AS VALID_TO")
        sql_parts.append(",\n    TRUE AS IS_CURRENT")

        return "\n".join(sql_parts) + ";"

    def _generate_select_clause(
        self,
        table_mapping: TableMapping,
        add_audit_columns: bool,
        alias: Optional[str] = None,
        indent: int = 0
    ) -> str:
        """Generate the SELECT clause with proper joins and transformations."""
        indent_str = " " * indent
        sql_parts = []

        sql_parts.append(f"{indent_str}SELECT")

        # Build select expressions
        select_expressions = []
        for cm in table_mapping.column_mappings:
            if cm.transformation and cm.transformation.strip():
                # Use transformation if provided
                expr = f"{cm.transformation} AS {cm.target_column}"
            else:
                # Simple column mapping
                table_prefix = f"{cm.source_table}." if cm.source_table else ""
                expr = f"{table_prefix}{cm.source_column} AS {cm.target_column}"

            select_expressions.append(f"{indent_str}    {expr}")

        # Add audit columns
        if add_audit_columns:
            select_expressions.append(f"{indent_str}    CURRENT_TIMESTAMP() AS ETL_INSERT_DATE")
            select_expressions.append(f"{indent_str}    CURRENT_TIMESTAMP() AS ETL_UPDATE_DATE")

        sql_parts.append(",\n".join(select_expressions))

        # FROM clause
        if table_mapping.source_tables:
            # Use the first source table as the main table
            main_table_alias = list(table_mapping.source_tables.keys())[0]
            main_table = table_mapping.source_tables[main_table_alias]
            sql_parts.append(
                f"{indent_str}FROM {main_table['database']}.{main_table['schema']}.{main_table['table']} {main_table_alias}"
            )

            # Add JOINs for additional source tables
            for table_alias in list(table_mapping.source_tables.keys())[1:]:
                src_table = table_mapping.source_tables[table_alias]
                sql_parts.append(
                    f"{indent_str}-- JOIN {src_table['database']}.{src_table['schema']}.{src_table['table']} {table_alias}"
                )
                sql_parts.append(f"{indent_str}-- ON <join_condition>  -- TODO: Define join condition")
        else:
            sql_parts.append(f"{indent_str}-- FROM <source_table>  -- TODO: Define source table")

        result = "\n".join(sql_parts)

        # Add outer alias if specified
        if alias:
            return f"(\n{result}\n{indent_str}) {alias}"

        return result

    def get_table_metadata(self, table_mapping: TableMapping) -> Dict[str, Any]:
        """
        Get metadata for all tables in the mapping.

        Args:
            table_mapping: Table mapping configuration

        Returns:
            Dictionary with metadata for source and target tables
        """
        metadata = {
            'target': {},
            'sources': {}
        }

        # Get target table metadata
        try:
            metadata['target']['columns'] = self.sf_conn.get_table_columns(
                table_mapping.target_database,
                table_mapping.target_schema,
                table_mapping.target_table
            )
            metadata['target']['primary_keys'] = self.sf_conn.get_table_primary_keys(
                table_mapping.target_database,
                table_mapping.target_schema,
                table_mapping.target_table
            )
        except Exception as e:
            logger.error(f"Error getting target table metadata: {e}")

        # Get source table metadata
        for alias, source in table_mapping.source_tables.items():
            try:
                metadata['sources'][alias] = {
                    'columns': self.sf_conn.get_table_columns(
                        source['database'],
                        source['schema'],
                        source['table']
                    ),
                    'primary_keys': self.sf_conn.get_table_primary_keys(
                        source['database'],
                        source['schema'],
                        source['table']
                    )
                }
            except Exception as e:
                logger.error(f"Error getting source table {alias} metadata: {e}")

        return metadata
