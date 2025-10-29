#!/usr/bin/env python3
"""
ELT Code Generator - Main Script
Orchestrates the entire process of reading Excel mappings, connecting to Snowflake,
and generating ELT SQL code.
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

from snowflake_connector import SnowflakeConnector
from excel_parser import ExcelMappingParser
from elt_generator import ELTCodeGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class ELTOrchestrator:
    """Orchestrates the ELT code generation process."""

    def __init__(
        self,
        excel_path: str,
        snowflake_account: str,
        snowflake_user: str,
        private_key_path: str,
        private_key_passphrase: Optional[str] = None,
        warehouse: Optional[str] = None,
        database: Optional[str] = None,
        schema: Optional[str] = None,
        role: Optional[str] = None
    ):
        """
        Initialize the ELT orchestrator.

        Args:
            excel_path: Path to Excel mapping document
            snowflake_account: Snowflake account identifier
            snowflake_user: Snowflake username
            private_key_path: Path to private key file
            private_key_passphrase: Private key passphrase (if encrypted)
            warehouse: Snowflake warehouse
            database: Snowflake database
            schema: Snowflake schema
            role: Snowflake role
        """
        self.excel_path = excel_path
        self.snowflake_account = snowflake_account
        self.snowflake_user = snowflake_user
        self.private_key_path = private_key_path
        self.private_key_passphrase = private_key_passphrase
        self.warehouse = warehouse
        self.database = database
        self.schema = schema
        self.role = role

    def run(
        self,
        output_file: Optional[str] = None,
        include_ddl: bool = True,
        include_truncate: bool = False,
        add_audit_columns: bool = True,
        validate_only: bool = False
    ) -> str:
        """
        Run the ELT code generation process.

        Args:
            output_file: Optional output file path for generated SQL
            include_ddl: Include DDL in generated code
            include_truncate: Include TRUNCATE for full loads
            add_audit_columns: Add audit columns
            validate_only: Only validate without generating code

        Returns:
            Generated SQL code
        """
        logger.info("=" * 80)
        logger.info("ELT Code Generator Starting")
        logger.info("=" * 80)

        # Step 1: Parse Excel mapping
        logger.info(f"Step 1: Parsing Excel mapping document: {self.excel_path}")
        excel_parser = ExcelMappingParser(self.excel_path)
        table_mapping = excel_parser.parse_mapping()
        excel_parser.close()

        logger.info(f"Parsed mapping: {table_mapping}")
        logger.info(f"  - Target: {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table}")
        logger.info(f"  - Load Type: {table_mapping.load_type}")
        logger.info(f"  - Source Tables: {len(table_mapping.source_tables)}")
        logger.info(f"  - Column Mappings: {len(table_mapping.column_mappings)}")

        # Step 2: Connect to Snowflake
        logger.info(f"\nStep 2: Connecting to Snowflake account: {self.snowflake_account}")
        sf_connector = SnowflakeConnector(
            account=self.snowflake_account,
            user=self.snowflake_user,
            private_key_path=self.private_key_path,
            private_key_passphrase=self.private_key_passphrase,
            warehouse=self.warehouse,
            database=self.database,
            schema=self.schema,
            role=self.role
        )

        try:
            sf_connector.connect()

            # Step 3: Validate tables (optional)
            if validate_only:
                logger.info("\nStep 3: Validating tables (validate-only mode)")
                self._validate_tables(sf_connector, table_mapping)
                logger.info("\nValidation complete!")
                return ""

            # Step 4: Generate ELT code
            logger.info("\nStep 3: Generating ELT SQL code")
            elt_generator = ELTCodeGenerator(sf_connector)

            sql_code = elt_generator.generate_elt_code(
                table_mapping=table_mapping,
                include_ddl=include_ddl,
                include_truncate=include_truncate,
                add_audit_columns=add_audit_columns
            )

            # Step 5: Output results
            logger.info("\nStep 4: Output results")

            if output_file:
                output_path = Path(output_file)
                output_path.write_text(sql_code)
                logger.info(f"SQL code written to: {output_file}")
            else:
                logger.info("\n" + "=" * 80)
                logger.info("Generated SQL Code:")
                logger.info("=" * 80)
                print("\n" + sql_code + "\n")
                logger.info("=" * 80)

            # Optional: Get and display metadata
            logger.info("\nTable Metadata Summary:")
            metadata = elt_generator.get_table_metadata(table_mapping)

            if metadata.get('target', {}).get('columns'):
                logger.info(f"  Target table columns: {len(metadata['target']['columns'])}")
                logger.info(f"  Target table primary keys: {metadata['target'].get('primary_keys', [])}")

            for alias, src_meta in metadata.get('sources', {}).items():
                if src_meta.get('columns'):
                    logger.info(f"  Source table {alias} columns: {len(src_meta['columns'])}")
                    logger.info(f"  Source table {alias} primary keys: {src_meta.get('primary_keys', [])}")

            logger.info("\n" + "=" * 80)
            logger.info("ELT Code Generation Complete!")
            logger.info("=" * 80)

            return sql_code

        finally:
            sf_connector.disconnect()

    def _validate_tables(self, sf_connector: SnowflakeConnector, table_mapping):
        """Validate that all tables exist."""
        # Check target
        target_exists = sf_connector.table_exists(
            table_mapping.target_database,
            table_mapping.target_schema,
            table_mapping.target_table
        )
        status = "EXISTS" if target_exists else "NOT FOUND"
        logger.info(f"  Target: {table_mapping.target_database}.{table_mapping.target_schema}.{table_mapping.target_table} - {status}")

        # Check sources
        for alias, source in table_mapping.source_tables.items():
            source_exists = sf_connector.table_exists(
                source['database'],
                source['schema'],
                source['table']
            )
            status = "EXISTS" if source_exists else "NOT FOUND"
            logger.info(f"  Source {alias}: {source['database']}.{source['schema']}.{source['table']} - {status}")


def load_config_from_env():
    """Load configuration from environment variables."""
    load_dotenv()

    return {
        'snowflake_account': os.getenv('SNOWFLAKE_ACCOUNT'),
        'snowflake_user': os.getenv('SNOWFLAKE_USER'),
        'private_key_path': os.getenv('SNOWFLAKE_PRIVATE_KEY_PATH'),
        'private_key_passphrase': os.getenv('SNOWFLAKE_PRIVATE_KEY_PASSPHRASE'),
        'warehouse': os.getenv('SNOWFLAKE_WAREHOUSE'),
        'database': os.getenv('SNOWFLAKE_DATABASE'),
        'schema': os.getenv('SNOWFLAKE_SCHEMA'),
        'role': os.getenv('SNOWFLAKE_ROLE')
    }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Generate Snowflake ELT code from Excel mapping documents.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate ELT code using environment variables for Snowflake connection
  python generate_elt.py mapping.xlsx

  # Specify Snowflake connection details explicitly
  python generate_elt.py mapping.xlsx \\
    --account myaccount \\
    --user myuser \\
    --key-path /path/to/private_key.pem

  # Save output to file
  python generate_elt.py mapping.xlsx -o output.sql

  # Validate tables only (don't generate code)
  python generate_elt.py mapping.xlsx --validate-only

Environment Variables:
  SNOWFLAKE_ACCOUNT              Snowflake account identifier
  SNOWFLAKE_USER                 Snowflake username
  SNOWFLAKE_PRIVATE_KEY_PATH     Path to private key file
  SNOWFLAKE_PRIVATE_KEY_PASSPHRASE  Passphrase for private key (optional)
  SNOWFLAKE_WAREHOUSE            Default warehouse
  SNOWFLAKE_DATABASE             Default database
  SNOWFLAKE_SCHEMA               Default schema
  SNOWFLAKE_ROLE                 Role to use
        """
    )

    parser.add_argument(
        'excel_file',
        help='Path to Excel mapping document'
    )

    parser.add_argument(
        '-o', '--output',
        help='Output file for generated SQL (prints to console if not specified)'
    )

    # Snowflake connection arguments
    parser.add_argument('--account', help='Snowflake account identifier')
    parser.add_argument('--user', help='Snowflake username')
    parser.add_argument('--key-path', help='Path to private key file')
    parser.add_argument('--key-passphrase', help='Private key passphrase')
    parser.add_argument('--warehouse', help='Snowflake warehouse')
    parser.add_argument('--database', help='Snowflake database')
    parser.add_argument('--schema', help='Snowflake schema')
    parser.add_argument('--role', help='Snowflake role')

    # Generation options
    parser.add_argument(
        '--no-ddl',
        action='store_true',
        help='Exclude DDL from generated code'
    )

    parser.add_argument(
        '--include-truncate',
        action='store_true',
        help='Include TRUNCATE statement for full loads'
    )

    parser.add_argument(
        '--no-audit-columns',
        action='store_true',
        help='Exclude audit columns from INSERT'
    )

    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate tables without generating code'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load configuration from environment
    config = load_config_from_env()

    # Override with command-line arguments
    if args.account:
        config['snowflake_account'] = args.account
    if args.user:
        config['snowflake_user'] = args.user
    if args.key_path:
        config['private_key_path'] = args.key_path
    if args.key_passphrase:
        config['private_key_passphrase'] = args.key_passphrase
    if args.warehouse:
        config['warehouse'] = args.warehouse
    if args.database:
        config['database'] = args.database
    if args.schema:
        config['schema'] = args.schema
    if args.role:
        config['role'] = args.role

    # Validate required parameters
    required_params = ['snowflake_account', 'snowflake_user', 'private_key_path']
    missing_params = [p for p in required_params if not config.get(p)]

    if missing_params:
        logger.error(f"Missing required parameters: {', '.join(missing_params)}")
        logger.error("Provide them via command-line arguments or environment variables")
        return 1

    try:
        orchestrator = ELTOrchestrator(
            excel_path=args.excel_file,
            snowflake_account=config['snowflake_account'],
            snowflake_user=config['snowflake_user'],
            private_key_path=config['private_key_path'],
            private_key_passphrase=config.get('private_key_passphrase'),
            warehouse=config.get('warehouse'),
            database=config.get('database'),
            schema=config.get('schema'),
            role=config.get('role')
        )

        orchestrator.run(
            output_file=args.output,
            include_ddl=not args.no_ddl,
            include_truncate=args.include_truncate,
            add_audit_columns=not args.no_audit_columns,
            validate_only=args.validate_only
        )

        return 0

    except KeyboardInterrupt:
        logger.info("\nOperation cancelled by user")
        return 1
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=args.verbose)
        return 1


if __name__ == '__main__':
    sys.exit(main())
