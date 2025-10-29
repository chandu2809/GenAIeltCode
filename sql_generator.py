"""
SQL Generator Orchestrator

This module orchestrates the complete pipeline:
1. Parse Excel mapping documents
2. Convert pseudo code to SQL using Claude
3. Generate output files with SQL transformations
"""

import logging
from pathlib import Path
from typing import List, Optional
import pandas as pd
from datetime import datetime

from excel_parser import ExcelMappingParser, MappingRule
from claude_sql_converter import ClaudeSQLConverter


logger = logging.getLogger(__name__)


class SQLGenerator:
    """Orchestrates the conversion of Excel mappings to SQL."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
        sheet_name: str = "Mappings"
    ):
        """
        Initialize the SQL Generator.

        Args:
            api_key: Anthropic API key (optional, can use env var)
            model: Claude model to use
            sheet_name: Name of sheet containing mappings in Excel
        """
        self.parser = ExcelMappingParser(sheet_name=sheet_name)
        self.converter = ClaudeSQLConverter(api_key=api_key, model=model)
        logger.info("SQL Generator initialized")

    def process_excel_file(
        self,
        excel_path: Path,
        output_dir: Optional[Path] = None
    ) -> List[MappingRule]:
        """
        Process an Excel mapping file and generate SQL.

        Args:
            excel_path: Path to Excel mapping document
            output_dir: Directory to save output files (default: same as input)

        Returns:
            List of MappingRule objects with generated SQL

        Raises:
            FileNotFoundError: If Excel file doesn't exist
            ValueError: If Excel format is invalid
        """
        logger.info(f"Processing Excel file: {excel_path}")

        # Parse Excel file
        mapping_rules = self.parser.parse_file(excel_path)

        if not mapping_rules:
            logger.warning("No mapping rules found in Excel file")
            return []

        logger.info(f"Found {len(mapping_rules)} mapping rules")

        # Convert each mapping to SQL
        for idx, rule in enumerate(mapping_rules, 1):
            logger.info(f"Processing rule {idx}/{len(mapping_rules)}: {rule.target_column}")

            try:
                sql = self.converter.convert_to_sql(
                    source_table=rule.source_table,
                    source_columns=rule.source_columns,
                    target_table=rule.target_table,
                    target_column=rule.target_column,
                    transformation_type=rule.transformation_type,
                    transformation_logic=rule.transformation_logic,
                    description=rule.description
                )

                rule.generated_sql = sql
                logger.info(f"  ✓ Generated SQL for {rule.target_column}")

            except Exception as e:
                logger.error(f"  ✗ Failed to generate SQL for {rule.target_column}: {e}")
                rule.generated_sql = f"-- ERROR: {str(e)}"

        # Generate output files
        if output_dir is None:
            output_dir = excel_path.parent

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        self._generate_outputs(mapping_rules, excel_path, output_dir)

        return mapping_rules

    def _generate_outputs(
        self,
        mapping_rules: List[MappingRule],
        excel_path: Path,
        output_dir: Path
    ):
        """
        Generate output files with SQL transformations.

        Args:
            mapping_rules: List of mapping rules with generated SQL
            excel_path: Original Excel file path (for naming)
            output_dir: Output directory
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = excel_path.stem

        # 1. Generate SQL script file
        sql_file = output_dir / f"{base_name}_transformations_{timestamp}.sql"
        self._generate_sql_script(mapping_rules, sql_file)

        # 2. Generate Excel report with results
        excel_file = output_dir / f"{base_name}_results_{timestamp}.xlsx"
        self._generate_excel_report(mapping_rules, excel_file)

        # 3. Generate CSV summary
        csv_file = output_dir / f"{base_name}_summary_{timestamp}.csv"
        self._generate_csv_summary(mapping_rules, csv_file)

        logger.info(f"\nGenerated outputs:")
        logger.info(f"  SQL Script: {sql_file}")
        logger.info(f"  Excel Report: {excel_file}")
        logger.info(f"  CSV Summary: {csv_file}")

    def _generate_sql_script(self, mapping_rules: List[MappingRule], output_path: Path):
        """Generate a SQL script file with all transformations."""
        logger.info(f"Generating SQL script: {output_path}")

        with open(output_path, 'w', encoding='utf-8') as f:
            # Header
            f.write("-- SQL Transformations\n")
            f.write(f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"-- Total transformations: {len(mapping_rules)}\n")
            f.write("\n")

            # Group by target table
            by_table = {}
            for rule in mapping_rules:
                if rule.target_table not in by_table:
                    by_table[rule.target_table] = []
                by_table[rule.target_table].append(rule)

            # Generate SQL for each table
            for table_name, rules in by_table.items():
                f.write(f"-- ========================================\n")
                f.write(f"-- Target Table: {table_name}\n")
                f.write(f"-- ========================================\n\n")

                # Generate SELECT statement example
                f.write(f"-- Example SELECT statement:\n")
                f.write(f"SELECT\n")

                for idx, rule in enumerate(rules):
                    comma = "," if idx < len(rules) - 1 else ""

                    if rule.generated_sql and not rule.generated_sql.startswith("-- ERROR"):
                        # Format the SQL expression
                        sql_expr = rule.generated_sql.strip()

                        # Add comment with transformation info
                        f.write(f"  -- {rule.transformation_type}: {rule.source_columns} -> {rule.target_column}\n")
                        if rule.description:
                            f.write(f"  -- {rule.description}\n")

                        # Add the SQL expression
                        f.write(f"  {sql_expr} AS {rule.target_column}{comma}\n")
                    else:
                        # Error case
                        f.write(f"  -- FAILED: {rule.target_column}\n")
                        f.write(f"  {rule.generated_sql}\n")
                        f.write(f"  NULL AS {rule.target_column}{comma}\n")

                    f.write("\n")

                # Get unique source tables
                source_tables = sorted(set(rule.source_table for rule in rules if rule.source_table))
                if source_tables:
                    f.write(f"FROM {', '.join(source_tables)}\n")

                f.write("\n\n")

    def _generate_excel_report(self, mapping_rules: List[MappingRule], output_path: Path):
        """Generate an Excel report with mapping rules and generated SQL."""
        logger.info(f"Generating Excel report: {output_path}")

        data = []
        for rule in mapping_rules:
            data.append({
                'Row': rule.row_number,
                'Source Table': rule.source_table,
                'Source Columns': rule.source_columns,
                'Target Table': rule.target_table,
                'Target Column': rule.target_column,
                'Transformation Type': rule.transformation_type,
                'Transformation Logic': rule.transformation_logic,
                'Description': rule.description or '',
                'Generated SQL': rule.generated_sql or '',
                'Status': 'Success' if rule.generated_sql and not rule.generated_sql.startswith('-- ERROR') else 'Failed'
            })

        df = pd.DataFrame(data)

        # Write to Excel with formatting
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Results', index=False)

            # Auto-adjust column widths
            worksheet = writer.sheets['Results']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)

    def _generate_csv_summary(self, mapping_rules: List[MappingRule], output_path: Path):
        """Generate a CSV summary of transformations."""
        logger.info(f"Generating CSV summary: {output_path}")

        data = []
        for rule in mapping_rules:
            data.append({
                'source_table': rule.source_table,
                'source_columns': rule.source_columns,
                'target_table': rule.target_table,
                'target_column': rule.target_column,
                'transformation_type': rule.transformation_type,
                'generated_sql': rule.generated_sql or '',
                'status': 'success' if rule.generated_sql and not rule.generated_sql.startswith('-- ERROR') else 'failed'
            })

        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False)


def main():
    """Example usage of SQLGenerator."""
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    parser = argparse.ArgumentParser(description='Generate SQL from Excel mapping documents')
    parser.add_argument('excel_file', type=str, help='Path to Excel mapping document')
    parser.add_argument('--output-dir', type=str, help='Output directory (default: same as input)')
    parser.add_argument('--sheet', type=str, default='Mappings', help='Sheet name (default: Mappings)')
    parser.add_argument('--model', type=str, default='claude-sonnet-4-20250514', help='Claude model')

    args = parser.parse_args()

    excel_path = Path(args.excel_file)
    output_dir = Path(args.output_dir) if args.output_dir else None

    try:
        generator = SQLGenerator(sheet_name=args.sheet, model=args.model)
        mapping_rules = generator.process_excel_file(excel_path, output_dir)

        success_count = sum(
            1 for r in mapping_rules
            if r.generated_sql and not r.generated_sql.startswith('-- ERROR')
        )

        print(f"\n{'='*60}")
        print(f"Processing complete!")
        print(f"  Total rules: {len(mapping_rules)}")
        print(f"  Successful: {success_count}")
        print(f"  Failed: {len(mapping_rules) - success_count}")
        print(f"{'='*60}\n")

    except Exception as e:
        logger.error(f"Error processing Excel file: {e}")
        raise


if __name__ == "__main__":
    main()
