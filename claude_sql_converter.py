"""
Claude SQL Converter

This module uses Claude AI to convert pseudo code transformation logic
into ANSI SQL statements.
"""

import logging
import os
from typing import Optional, Dict, List
from anthropic import Anthropic
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class ClaudeSQLConverter:
    """Converts pseudo code to ANSI SQL using Claude AI."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize the Claude SQL converter.

        Args:
            api_key: Anthropic API key (if not provided, reads from ANTHROPIC_API_KEY env var)
            model: Claude model to use (default: claude-sonnet-4-20250514)
        """
        # Load environment variables from .env file
        load_dotenv()

        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")

        if not self.api_key:
            raise ValueError(
                "Anthropic API key not found. Please either:\n"
                "1. Set ANTHROPIC_API_KEY environment variable\n"
                "2. Create a .env file with ANTHROPIC_API_KEY=your_key\n"
                "3. Pass api_key parameter to ClaudeSQLConverter"
            )

        self.client = Anthropic(api_key=self.api_key)
        self.model = model
        logger.info(f"Initialized Claude SQL Converter with model: {model}")

    def _build_conversion_prompt(
        self,
        source_table: str,
        source_columns: str,
        target_table: str,
        target_column: str,
        transformation_type: str,
        transformation_logic: str,
        description: Optional[str] = None
    ) -> str:
        """
        Build a structured prompt for Claude to convert pseudo code to SQL.

        Args:
            source_table: Source table name
            source_columns: Source column(s) - comma-separated if multiple
            target_table: Target table name
            target_column: Target column name
            transformation_type: Type of transformation
            transformation_logic: Pseudo code describing the transformation
            description: Optional description

        Returns:
            Formatted prompt string
        """
        prompt = f"""You are a SQL expert. Convert the following transformation logic into ANSI SQL.

**Context:**
- Source Table: {source_table}
- Source Column(s): {source_columns}
- Target Table: {target_table}
- Target Column: {target_column}
- Transformation Type: {transformation_type}
{f'- Description: {description}' if description else ''}

**Transformation Logic (Pseudo Code):**
{transformation_logic}

**Requirements:**
1. Generate ANSI SQL compatible code (portable across databases)
2. Output ONLY the SQL expression for the target column
3. Do NOT include SELECT, FROM, or WHERE clauses - just the column expression
4. Use standard SQL functions (CONCAT, SUBSTRING, CAST, CASE, etc.)
5. If multiple source columns are used, reference them by name
6. Format the SQL clearly and concisely
7. Do NOT include explanations or markdown - ONLY the SQL code

**Example Format:**
For concatenation: CONCAT(first_name, ' ', last_name)
For extraction: EXTRACT(YEAR FROM order_date)
For calculation: price * 1.1
For conditional: CASE WHEN status = 'active' THEN 1 ELSE 0 END

**Output the SQL expression:**"""

        return prompt

    def convert_to_sql(
        self,
        source_table: str,
        source_columns: str,
        target_table: str,
        target_column: str,
        transformation_type: str,
        transformation_logic: str,
        description: Optional[str] = None
    ) -> str:
        """
        Convert pseudo code transformation logic to ANSI SQL.

        Args:
            source_table: Source table name
            source_columns: Source column(s) - comma-separated if multiple
            target_table: Target table name
            target_column: Target column name
            transformation_type: Type of transformation
            transformation_logic: Pseudo code describing the transformation
            description: Optional description

        Returns:
            Generated ANSI SQL expression

        Raises:
            Exception: If API call fails
        """
        logger.info(f"Converting: {source_columns} -> {target_column} ({transformation_type})")

        prompt = self._build_conversion_prompt(
            source_table=source_table,
            source_columns=source_columns,
            target_table=target_table,
            target_column=target_column,
            transformation_type=transformation_type,
            transformation_logic=transformation_logic,
            description=description
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                temperature=0,  # Deterministic output for code generation
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Extract SQL from response
            sql_code = response.content[0].text.strip()

            # Clean up common formatting issues
            sql_code = self._cleanup_sql(sql_code)

            logger.debug(f"Generated SQL: {sql_code}")
            return sql_code

        except Exception as e:
            logger.error(f"Error calling Claude API: {e}")
            raise

    def _cleanup_sql(self, sql: str) -> str:
        """
        Clean up generated SQL code.

        Args:
            sql: Raw SQL from Claude

        Returns:
            Cleaned SQL
        """
        # Remove markdown code blocks if present
        if sql.startswith("```"):
            lines = sql.split("\n")
            # Remove first line (```sql or ```)
            lines = lines[1:]
            # Remove last line if it's closing ```
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            sql = "\n".join(lines).strip()

        # Remove any trailing semicolons
        sql = sql.rstrip(";").strip()

        return sql

    def convert_batch(self, mappings: List[Dict]) -> List[Dict]:
        """
        Convert a batch of mappings to SQL.

        Args:
            mappings: List of mapping dictionaries with keys matching convert_to_sql params

        Returns:
            List of mappings with 'generated_sql' added
        """
        results = []

        for idx, mapping in enumerate(mappings, 1):
            logger.info(f"Processing mapping {idx}/{len(mappings)}")

            try:
                sql = self.convert_to_sql(
                    source_table=mapping['source_table'],
                    source_columns=mapping['source_columns'],
                    target_table=mapping['target_table'],
                    target_column=mapping['target_column'],
                    transformation_type=mapping['transformation_type'],
                    transformation_logic=mapping['transformation_logic'],
                    description=mapping.get('description')
                )

                result = mapping.copy()
                result['generated_sql'] = sql
                result['conversion_status'] = 'success'
                results.append(result)

            except Exception as e:
                logger.error(f"Failed to convert mapping {idx}: {e}")
                result = mapping.copy()
                result['generated_sql'] = None
                result['conversion_status'] = 'failed'
                result['error'] = str(e)
                results.append(result)

        success_count = sum(1 for r in results if r['conversion_status'] == 'success')
        logger.info(f"Batch conversion complete: {success_count}/{len(mappings)} successful")

        return results


def main():
    """Example usage of ClaudeSQLConverter."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        converter = ClaudeSQLConverter()

        # Example conversion
        print("\nExample: Converting pseudo code to SQL\n")

        sql = converter.convert_to_sql(
            source_table="customers",
            source_columns="first_name, last_name",
            target_table="customer_summary",
            target_column="full_name",
            transformation_type="Concatenation",
            transformation_logic="Combine first_name and last_name with a space in between",
            description="Create full name from name parts"
        )

        print(f"Generated SQL:\n{sql}\n")

    except ValueError as e:
        print(f"\nError: {e}\n")
        print("To use this module, set up your Anthropic API key:")
        print("  export ANTHROPIC_API_KEY='your_key_here'")
        print("Or create a .env file with:")
        print("  ANTHROPIC_API_KEY=your_key_here")


if __name__ == "__main__":
    main()
