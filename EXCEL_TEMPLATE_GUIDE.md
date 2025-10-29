# Excel Mapping Document Template Guide

This guide explains how to structure your Excel mapping documents for use with the ELT code generator.

## Excel Document Structure

Your Excel document should contain at least one sheet with column mappings, and optionally a configuration sheet.

### Sheet 1: Mapping (Column Mappings)

This sheet contains the column-level mappings from source to target tables.

**Required Columns:**
- `Target Column`: The name of the column in the target table
- `Source Column`: The name of the column in the source table
- `Source Table`: Alias or name of the source table (if multiple sources)

**Optional Columns:**
- `Transformation`: SQL transformation logic (e.g., `UPPER(SRC1.CUSTOMER_NAME)`, `CAST(SRC1.AMOUNT AS DECIMAL(18,2))`)
- `Data Type`: Target column data type
- `Is Key`: Whether this column is part of the key (Y/N) - used for MERGE and incremental loads
- `Is Nullable`: Whether this column can be NULL (Y/N)

**Example:**

| Target Column | Source Table | Source Column | Transformation | Data Type | Is Key | Is Nullable |
|--------------|--------------|---------------|----------------|-----------|--------|-------------|
| CUSTOMER_ID | SRC1 | CUST_ID | | NUMBER | Y | N |
| CUSTOMER_NAME | SRC1 | CUST_NAME | UPPER(SRC1.CUST_NAME) | VARCHAR(100) | N | N |
| EMAIL | SRC1 | EMAIL_ADDR | | VARCHAR(255) | N | Y |
| ORDER_COUNT | SRC2 | ORDER_CNT | | NUMBER | N | Y |
| TOTAL_AMOUNT | SRC2 | TOTAL_AMT | CAST(SRC2.TOTAL_AMT AS DECIMAL(18,2)) | DECIMAL(18,2) | N | Y |
| LAST_ORDER_DATE | SRC2 | LAST_ORD_DT | | DATE | N | Y |

### Sheet 2: Config (Optional Configuration)

This sheet contains configuration information about the target table and source tables.

#### Option 1: Key-Value Format

| Key | Value |
|-----|-------|
| Target Database | ANALYTICS_DB |
| Target Schema | DW |
| Target Table | DIM_CUSTOMER |
| Load Type | MERGE |

#### Option 2: Source Tables Format

If you have multiple source tables, you can define them here:

| Source Alias | Database | Schema | Table |
|-------------|----------|---------|--------|
| SRC1 | RAW_DB | PUBLIC | CUSTOMERS |
| SRC2 | RAW_DB | PUBLIC | ORDERS |

**Supported Load Types:**
- `FULL`: Full load (truncate and reload all data)
- `INCREMENTAL`: Insert only new records (based on key columns)
- `MERGE`: Update existing records and insert new ones
- `SCD2`: Slowly Changing Dimension Type 2 (with history tracking)

## Complete Example

### Mapping Sheet

| Target Column | Source Table | Source Column | Transformation | Data Type | Is Key | Is Nullable |
|--------------|--------------|---------------|----------------|-----------|--------|-------------|
| PRODUCT_ID | SRC | PROD_ID | | NUMBER(10) | Y | N |
| PRODUCT_NAME | SRC | PROD_NAME | TRIM(SRC.PROD_NAME) | VARCHAR(200) | N | N |
| CATEGORY | SRC | CATEGORY_CODE | | VARCHAR(50) | N | Y |
| PRICE | SRC | UNIT_PRICE | ROUND(SRC.UNIT_PRICE, 2) | DECIMAL(18,2) | N | Y |
| IS_ACTIVE | SRC | ACTIVE_FLAG | CASE WHEN SRC.ACTIVE_FLAG = 'Y' THEN TRUE ELSE FALSE END | BOOLEAN | N | N |

### Config Sheet (Key-Value Format)

| Key | Value |
|-----|-------|
| Target Database | DW_DB |
| Target Schema | DIMENSIONS |
| Target Table | DIM_PRODUCT |
| Load Type | MERGE |

### Config Sheet (Source Tables Format)

| Source Alias | Database | Schema | Table |
|-------------|----------|---------|--------|
| SRC | SOURCE_DB | STAGING | STG_PRODUCTS |

## Tips

1. **Sheet Names**: The tool will automatically detect sheets named "Mapping", "Column", "Config", or "Target". Otherwise, it uses the first sheet for mappings.

2. **Source Table Alias**: Use consistent aliases (like SRC1, SRC2) when you have multiple source tables. These aliases are used in JOIN clauses.

3. **Transformations**: You can include complex SQL transformations:
   - Type casting: `CAST(column AS TYPE)`
   - String functions: `UPPER()`, `TRIM()`, `SUBSTRING()`
   - Date functions: `TO_DATE()`, `DATEADD()`
   - Case statements: `CASE WHEN ... THEN ... END`
   - Aggregations: `SUM()`, `COUNT()`, etc.

4. **Key Columns**: Mark key columns (Is Key = Y) for:
   - INCREMENTAL loads: To identify new records
   - MERGE loads: To match records for updates
   - SCD2 loads: To identify business keys

5. **Null Handling**: Set Is Nullable = N for required columns

6. **Join Conditions**: If you have multiple source tables, you may need to manually add JOIN conditions to the generated SQL.

## Sample Files

You can create your Excel file using any of these approaches:
1. Use the template structure shown above
2. Export from your data modeling tool
3. Generate from metadata queries

## Validation

Before running the generator:
1. Ensure all target columns have corresponding source columns
2. Verify transformations are valid SQL
3. Check that key columns are properly marked
4. Confirm source and target table names match Snowflake objects
