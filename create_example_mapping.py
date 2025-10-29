"""
Create Example Excel Mapping Document

This script generates an example Excel mapping document with sample transformations
to demonstrate the expected format for the pipeline.
"""

import pandas as pd
from pathlib import Path
import logging


logger = logging.getLogger(__name__)


def create_example_mapping(output_path: Path = Path("example_mapping.xlsx")):
    """
    Create an example Excel mapping document.

    Args:
        output_path: Path where to save the Excel file
    """
    # Sample mapping data
    mappings = [
        {
            'Source Table': 'customers',
            'Source Column(s)': 'first_name, last_name',
            'Target Table': 'customer_summary',
            'Target Column': 'full_name',
            'Transformation Type': 'Concatenation',
            'Transformation Logic (Pseudo Code)': 'Combine first_name and last_name with a space in between',
            'Description': 'Create full name from first and last name'
        },
        {
            'Source Table': 'orders',
            'Source Column(s)': 'order_date',
            'Target Table': 'order_summary',
            'Target Column': 'order_year',
            'Transformation Type': 'Date Extraction',
            'Transformation Logic (Pseudo Code)': 'Extract the year from order_date',
            'Description': 'Get year from order date for reporting'
        },
        {
            'Source Table': 'orders',
            'Source Column(s)': 'order_date',
            'Target Table': 'order_summary',
            'Target Column': 'order_month',
            'Transformation Type': 'Date Extraction',
            'Transformation Logic (Pseudo Code)': 'Extract the month number (1-12) from order_date',
            'Description': 'Get month from order date'
        },
        {
            'Source Table': 'products',
            'Source Column(s)': 'price, currency, exchange_rate',
            'Target Table': 'product_catalog',
            'Target Column': 'price_usd',
            'Transformation Type': 'Conditional Calculation',
            'Transformation Logic (Pseudo Code)': 'If currency is not USD, multiply price by exchange_rate, otherwise use price as-is',
            'Description': 'Convert all prices to USD'
        },
        {
            'Source Table': 'customers',
            'Source Column(s)': 'email',
            'Target Table': 'customer_summary',
            'Target Column': 'email_domain',
            'Transformation Type': 'String Extraction',
            'Transformation Logic (Pseudo Code)': 'Extract everything after the @ symbol from email address',
            'Description': 'Get email domain for segmentation'
        },
        {
            'Source Table': 'orders',
            'Source Column(s)': 'total_amount',
            'Target Table': 'order_summary',
            'Target Column': 'amount_category',
            'Transformation Type': 'Categorization',
            'Transformation Logic (Pseudo Code)': 'If total_amount < 100 then "Small", if between 100 and 500 then "Medium", otherwise "Large"',
            'Description': 'Categorize orders by amount'
        },
        {
            'Source Table': 'products',
            'Source Column(s)': 'product_name',
            'Target Table': 'product_catalog',
            'Target Column': 'product_name_upper',
            'Transformation Type': 'String Transformation',
            'Transformation Logic (Pseudo Code)': 'Convert product_name to uppercase',
            'Description': 'Standardize product names'
        },
        {
            'Source Table': 'customers',
            'Source Column(s)': 'phone',
            'Target Table': 'customer_summary',
            'Target Column': 'phone_cleaned',
            'Transformation Type': 'String Cleaning',
            'Transformation Logic (Pseudo Code)': 'Remove all non-digit characters from phone number',
            'Description': 'Clean phone numbers for consistency'
        },
        {
            'Source Table': 'orders',
            'Source Column(s)': 'status',
            'Target Table': 'order_summary',
            'Target Column': 'is_active',
            'Transformation Type': 'Boolean Conversion',
            'Transformation Logic (Pseudo Code)': 'Return 1 if status is "active", otherwise return 0',
            'Description': 'Convert status to boolean flag'
        },
        {
            'Source Table': 'customers',
            'Source Column(s)': 'registration_date',
            'Target Table': 'customer_summary',
            'Target Column': 'days_since_registration',
            'Transformation Type': 'Date Calculation',
            'Transformation Logic (Pseudo Code)': 'Calculate number of days between registration_date and current date',
            'Description': 'Calculate customer tenure'
        },
        {
            'Source Table': 'products',
            'Source Column(s)': 'price',
            'Target Table': 'product_catalog',
            'Target Column': 'price_with_tax',
            'Transformation Type': 'Calculation',
            'Transformation Logic (Pseudo Code)': 'Multiply price by 1.1 to add 10% tax',
            'Description': 'Calculate price including tax'
        },
        {
            'Source Table': 'customers',
            'Source Column(s)': 'middle_name',
            'Target Table': 'customer_summary',
            'Target Column': 'middle_initial',
            'Transformation Type': 'String Extraction',
            'Transformation Logic (Pseudo Code)': 'Get the first character of middle_name, or empty string if middle_name is null',
            'Description': 'Extract middle initial'
        }
    ]

    # Create DataFrame
    df = pd.DataFrame(mappings)

    # Write to Excel with formatting
    logger.info(f"Creating example mapping document: {output_path}")

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Mappings', index=False)

        # Get the worksheet
        worksheet = writer.sheets['Mappings']

        # Set column widths
        column_widths = {
            'A': 15,  # Source Table
            'B': 25,  # Source Column(s)
            'C': 15,  # Target Table
            'D': 20,  # Target Column
            'E': 22,  # Transformation Type
            'F': 60,  # Transformation Logic
            'G': 40   # Description
        }

        for col, width in column_widths.items():
            worksheet.column_dimensions[col].width = width

        # Format header row
        from openpyxl.styles import Font, PatternFill, Alignment

        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')

        # Wrap text in transformation logic column
        for row in range(2, len(mappings) + 2):
            worksheet[f'F{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            worksheet[f'G{row}'].alignment = Alignment(wrap_text=True, vertical='top')

    logger.info(f"✓ Created example mapping document with {len(mappings)} sample transformations")
    logger.info(f"  File: {output_path.absolute()}")

    print(f"\nExample mapping document created: {output_path}")
    print(f"Total sample transformations: {len(mappings)}")
    print("\nSample transformations included:")
    print("  - String concatenation")
    print("  - Date extraction (year, month)")
    print("  - Conditional calculations")
    print("  - String operations (upper, substring, cleaning)")
    print("  - Categorization")
    print("  - Boolean conversions")
    print("  - Date calculations")
    print("  - Arithmetic operations")


def main():
    """Main entry point."""
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    parser = argparse.ArgumentParser(
        description='Create an example Excel mapping document'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='example_mapping.xlsx',
        help='Output file path (default: example_mapping.xlsx)'
    )

    args = parser.parse_args()

    output_path = Path(args.output)

    # Check if file exists
    if output_path.exists():
        response = input(f"\nFile '{output_path}' already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Cancelled.")
            return

    create_example_mapping(output_path)


if __name__ == "__main__":
    main()
