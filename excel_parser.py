"""
Excel Mapping Document Parser

This module reads Excel mapping documents that contain:
- Source table and column information
- Target table and column information
- Transformation types
- Transformation logic in pseudo code

Expected Excel structure:
- Sheet name: "Mappings" (configurable)
- Columns:
  - Source Table
  - Source Column(s)
  - Target Table
  - Target Column
  - Transformation Type
  - Transformation Logic (Pseudo Code)
  - Description (optional)
"""

import logging
from typing import List, Dict, Optional
from pathlib import Path
import pandas as pd
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class MappingRule:
    """Represents a single mapping rule from the Excel document."""
    source_table: str
    source_columns: str  # Can be comma-separated for multiple columns
    target_table: str
    target_column: str
    transformation_type: str
    transformation_logic: str
    description: Optional[str] = None
    generated_sql: Optional[str] = None
    row_number: Optional[int] = None  # Track row in Excel for error reporting

    def __str__(self):
        return (f"MappingRule(row={self.row_number}, "
                f"{self.source_table}.{self.source_columns} -> "
                f"{self.target_table}.{self.target_column}, "
                f"type={self.transformation_type})")


class ExcelMappingParser:
    """Parser for Excel mapping documents."""

    # Expected column names (case-insensitive)
    EXPECTED_COLUMNS = {
        'source_table': ['source table', 'source_table', 'src_table', 'from_table'],
        'source_columns': ['source column', 'source columns', 'source_columns', 'source column(s)',
                          'src_column', 'src_columns', 'from_column', 'from_columns'],
        'target_table': ['target table', 'target_table', 'tgt_table', 'to_table',
                        'destination_table', 'dest_table'],
        'target_column': ['target column', 'target_column', 'tgt_column', 'to_column',
                         'destination_column', 'dest_column'],
        'transformation_type': ['transformation type', 'transformation_type', 'trans_type',
                               'type', 'transform_type'],
        'transformation_logic': ['transformation logic', 'transformation_logic', 'logic',
                                'pseudo code', 'pseudocode', 'pseudo_code', 'transform_logic',
                                'transformation logic (pseudo code)'],
        'description': ['description', 'desc', 'notes', 'comments']
    }

    def __init__(self, sheet_name: str = "Mappings"):
        """
        Initialize the parser.

        Args:
            sheet_name: Name of the sheet containing mappings (default: "Mappings")
        """
        self.sheet_name = sheet_name

    def _normalize_column_name(self, column: str) -> Optional[str]:
        """
        Normalize Excel column names to standard field names.

        Args:
            column: Column name from Excel

        Returns:
            Normalized field name or None if not recognized
        """
        column_lower = column.lower().strip()

        for field_name, possible_names in self.EXPECTED_COLUMNS.items():
            if column_lower in possible_names:
                return field_name

        return None

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize DataFrame column names.

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with normalized column names
        """
        column_mapping = {}
        for col in df.columns:
            normalized = self._normalize_column_name(col)
            if normalized:
                column_mapping[col] = normalized
            else:
                logger.warning(f"Column '{col}' not recognized, keeping as-is")

        return df.rename(columns=column_mapping)

    def _validate_required_columns(self, df: pd.DataFrame) -> None:
        """
        Validate that all required columns are present.

        Args:
            df: DataFrame to validate

        Raises:
            ValueError: If required columns are missing
        """
        required = ['source_table', 'source_columns', 'target_table',
                   'target_column', 'transformation_type', 'transformation_logic']

        missing = [col for col in required if col not in df.columns]

        if missing:
            available = list(df.columns)
            raise ValueError(
                f"Missing required columns: {missing}\n"
                f"Available columns: {available}\n"
                f"Please ensure your Excel file has the correct column headers."
            )

    def parse_file(self, file_path: Path) -> List[MappingRule]:
        """
        Parse an Excel mapping document.

        Args:
            file_path: Path to the Excel file

        Returns:
            List of MappingRule objects

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {file_path}")

        logger.info(f"Parsing Excel mapping document: {file_path}")

        try:
            # Try to read the specified sheet
            df = pd.read_excel(file_path, sheet_name=self.sheet_name)
            logger.info(f"Found sheet '{self.sheet_name}' with {len(df)} rows")
        except ValueError:
            # Sheet not found, try to read first sheet
            logger.warning(f"Sheet '{self.sheet_name}' not found, reading first sheet")
            df = pd.read_excel(file_path, sheet_name=0)

        # Normalize column names
        df = self._normalize_columns(df)

        # Validate required columns
        self._validate_required_columns(df)

        # Remove empty rows
        df = df.dropna(how='all')

        # Parse each row into a MappingRule
        mapping_rules = []

        for idx, row in df.iterrows():
            # Skip rows where essential fields are empty
            if pd.isna(row.get('source_columns')) or pd.isna(row.get('target_column')):
                logger.debug(f"Skipping row {idx + 2} (empty source/target)")
                continue

            if pd.isna(row.get('transformation_logic')):
                logger.warning(f"Row {idx + 2}: Missing transformation logic, skipping")
                continue

            try:
                rule = MappingRule(
                    source_table=str(row.get('source_table', '')).strip(),
                    source_columns=str(row.get('source_columns', '')).strip(),
                    target_table=str(row.get('target_table', '')).strip(),
                    target_column=str(row.get('target_column', '')).strip(),
                    transformation_type=str(row.get('transformation_type', '')).strip(),
                    transformation_logic=str(row.get('transformation_logic', '')).strip(),
                    description=str(row.get('description', '')).strip() if pd.notna(row.get('description')) else None,
                    row_number=idx + 2  # Excel rows are 1-indexed, +1 for header
                )

                mapping_rules.append(rule)
                logger.debug(f"Parsed: {rule}")

            except Exception as e:
                logger.error(f"Error parsing row {idx + 2}: {e}")
                continue

        logger.info(f"Successfully parsed {len(mapping_rules)} mapping rules")
        return mapping_rules

    def get_sheet_names(self, file_path: Path) -> List[str]:
        """
        Get list of sheet names in an Excel file.

        Args:
            file_path: Path to the Excel file

        Returns:
            List of sheet names
        """
        excel_file = pd.ExcelFile(file_path)
        return excel_file.sheet_names


def main():
    """Example usage of the ExcelMappingParser."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    parser = ExcelMappingParser()

    # Example: Parse a mapping file
    file_path = Path("example_mapping.xlsx")

    if file_path.exists():
        try:
            rules = parser.parse_file(file_path)
            print(f"\nParsed {len(rules)} mapping rules:\n")
            for rule in rules:
                print(f"  {rule}")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"Example file not found: {file_path}")
        print("Create an example mapping document first.")


if __name__ == "__main__":
    main()
