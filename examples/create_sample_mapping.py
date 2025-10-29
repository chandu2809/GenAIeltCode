#!/usr/bin/env python3
"""
Create a sample Excel mapping document for demonstration purposes.
"""

import pandas as pd
from pathlib import Path

def create_sample_mapping():
    """Create a sample Excel mapping document."""

    # Create mapping data
    mapping_data = {
        'Target Column': [
            'CUSTOMER_ID',
            'CUSTOMER_NAME',
            'EMAIL',
            'PHONE',
            'REGISTRATION_DATE',
            'STATUS',
            'TOTAL_ORDERS',
            'TOTAL_SPENT'
        ],
        'Source Table': [
            'SRC1',
            'SRC1',
            'SRC1',
            'SRC1',
            'SRC1',
            'SRC1',
            'SRC2',
            'SRC2'
        ],
        'Source Column': [
            'CUST_ID',
            'CUST_NAME',
            'EMAIL_ADDR',
            'PHONE_NUM',
            'REG_DATE',
            'STATUS_CODE',
            'ORDER_COUNT',
            'TOTAL_AMOUNT'
        ],
        'Transformation': [
            '',
            'UPPER(TRIM(SRC1.CUST_NAME))',
            'LOWER(TRIM(SRC1.EMAIL_ADDR))',
            'REGEXP_REPLACE(SRC1.PHONE_NUM, \'[^0-9]\', \'\')',
            'TO_DATE(SRC1.REG_DATE)',
            'CASE WHEN SRC1.STATUS_CODE = \'A\' THEN \'ACTIVE\' ELSE \'INACTIVE\' END',
            'COALESCE(SRC2.ORDER_COUNT, 0)',
            'ROUND(COALESCE(SRC2.TOTAL_AMOUNT, 0), 2)'
        ],
        'Data Type': [
            'NUMBER(10)',
            'VARCHAR(100)',
            'VARCHAR(255)',
            'VARCHAR(20)',
            'DATE',
            'VARCHAR(20)',
            'NUMBER(10)',
            'DECIMAL(18,2)'
        ],
        'Is Key': [
            'Y',
            'N',
            'N',
            'N',
            'N',
            'N',
            'N',
            'N'
        ],
        'Is Nullable': [
            'N',
            'N',
            'Y',
            'Y',
            'N',
            'N',
            'Y',
            'Y'
        ]
    }

    # Create config data (key-value format)
    config_data = {
        'Key': [
            'Target Database',
            'Target Schema',
            'Target Table',
            'Load Type'
        ],
        'Value': [
            'ANALYTICS_DB',
            'DW',
            'DIM_CUSTOMER',
            'MERGE'
        ]
    }

    # Create source tables data
    source_tables_data = {
        'Source Alias': ['SRC1', 'SRC2'],
        'Database': ['RAW_DB', 'RAW_DB'],
        'Schema': ['PUBLIC', 'PUBLIC'],
        'Table': ['CUSTOMERS', 'CUSTOMER_ORDERS']
    }

    # Create DataFrames
    df_mapping = pd.DataFrame(mapping_data)
    df_config = pd.DataFrame(config_data)
    df_sources = pd.DataFrame(source_tables_data)

    # Append source tables to config
    df_config_combined = pd.concat([
        df_config,
        pd.DataFrame({'Key': [''], 'Value': ['']}),  # Empty row
        pd.DataFrame({'Key': ['Source Tables'], 'Value': ['']}),  # Header
        df_sources.rename(columns={'Source Alias': 'Key', 'Database': 'Value'}).assign(
            Schema=df_sources['Schema'],
            Table=df_sources['Table']
        )
    ], ignore_index=True)

    # Create output path
    output_path = Path(__file__).parent / 'sample_mapping.xlsx'

    # Write to Excel
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df_mapping.to_excel(writer, sheet_name='Mapping', index=False)
        df_config.to_excel(writer, sheet_name='Config', index=False)
        df_sources.to_excel(writer, sheet_name='Source Tables', index=False)

    print(f"Sample mapping document created: {output_path}")
    print("\nMapping Sheet Preview:")
    print(df_mapping.to_string(index=False))
    print("\nConfig Sheet Preview:")
    print(df_config.to_string(index=False))
    print("\nSource Tables Preview:")
    print(df_sources.to_string(index=False))

if __name__ == '__main__':
    create_sample_mapping()
