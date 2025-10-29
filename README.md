# GenAI ELT Code Generator

A comprehensive Python toolkit for generating Snowflake ELT (Extract, Load, Transform) code from Excel mapping documents. This project includes both an Excel file monitoring utility and an automated ELT code generator that connects to Snowflake to read table DDL and generate production-ready SQL code.

## Features

### ELT Code Generator (NEW)
- Connects to Snowflake using key pair authentication
- Parses Excel mapping documents to understand source-to-target table relationships
- Automatically reads DDL from Snowflake for both source and target tables
- Generates production-ready ELT SQL code with multiple load strategies:
  - **FULL**: Complete table reload with optional truncate
  - **INCREMENTAL**: Insert only new records based on keys
  - **MERGE**: Update existing records and insert new ones
  - **SCD2**: Slowly Changing Dimension Type 2 with history tracking
- Supports complex column transformations
- Adds audit columns automatically
- Validates table existence before code generation

### Excel File Monitor
- Monitors a specified folder and all its subdirectories
- Detects Excel files (.xlsx, .xls, .xlsm, .xlsb) modified within the past 24 hours
- Runs continuously with configurable check intervals
- Reports new files and files that are no longer "recent"
- Displays detailed file information (path, modification time, size)
- Supports single-run mode for one-time checks

## Requirements

- Python 3.7 or higher
- Snowflake account with key pair authentication configured
- Excel mapping documents following the template format

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd GenAIeltCode
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure Snowflake authentication:
```bash
cp .env.example .env
# Edit .env with your Snowflake credentials
```

## Usage

### ELT Code Generator

#### Quick Start

1. Create your Excel mapping document (see [Excel Template Guide](EXCEL_TEMPLATE_GUIDE.md))

2. Set up your Snowflake connection in `.env`:
```bash
SNOWFLAKE_ACCOUNT=myorg-account123
SNOWFLAKE_USER=myuser
SNOWFLAKE_PRIVATE_KEY_PATH=/path/to/private_key.pem
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=MY_DB
SNOWFLAKE_SCHEMA=MY_SCHEMA
```

3. Generate ELT code:
```bash
python generate_elt.py your_mapping.xlsx
```

#### Advanced Usage

**Save output to file:**
```bash
python generate_elt.py mapping.xlsx -o output.sql
```

**Specify connection details explicitly:**
```bash
python generate_elt.py mapping.xlsx \
  --account myaccount \
  --user myuser \
  --key-path /path/to/key.pem \
  --warehouse COMPUTE_WH
```

**Include TRUNCATE for full loads:**
```bash
python generate_elt.py mapping.xlsx --include-truncate
```

**Validate tables only (no code generation):**
```bash
python generate_elt.py mapping.xlsx --validate-only
```

**Exclude DDL from output:**
```bash
python generate_elt.py mapping.xlsx --no-ddl
```

#### Command-Line Options

```
positional arguments:
  excel_file            Path to Excel mapping document

optional arguments:
  -h, --help            Show help message
  -o, --output FILE     Output file for generated SQL
  --account ACCOUNT     Snowflake account identifier
  --user USER           Snowflake username
  --key-path PATH       Path to private key file
  --key-passphrase PASS Private key passphrase
  --warehouse WH        Snowflake warehouse
  --database DB         Snowflake database
  --schema SCHEMA       Snowflake schema
  --role ROLE           Snowflake role
  --no-ddl              Exclude DDL from output
  --include-truncate    Include TRUNCATE for full loads
  --no-audit-columns    Exclude audit columns
  --validate-only       Only validate tables
  -v, --verbose         Enable verbose logging
```

### Excel File Monitor

#### Basic Usage

Monitor the current directory:
```bash
python excel_monitor.py .
```

Monitor a specific folder:
```bash
python excel_monitor.py /path/to/folder
```

#### Advanced Options

**Custom check interval** (check every 5 minutes):
```bash
python excel_monitor.py /path/to/folder --interval 300
```

**Single check** (run once and exit):
```bash
python excel_monitor.py /path/to/folder --once
```

**Verbose logging**:
```bash
python excel_monitor.py /path/to/folder --verbose
```

### Command-Line Arguments

```
positional arguments:
  folder                Path to the folder to monitor

optional arguments:
  -h, --help            Show help message and exit
  -i, --interval SECONDS
                        Check interval in seconds (default: 60)
  --once                Run once and exit (do not monitor continuously)
  -v, --verbose         Enable verbose logging
```

## Example Output

```
2025-10-28 10:30:15 - INFO - Starting Excel monitor on folder: /home/user/documents
2025-10-28 10:30:15 - INFO - Check interval: 60 seconds
2025-10-28 10:30:15 - INFO - Monitoring for files modified within the past 24 hours
2025-10-28 10:30:15 - INFO - Press Ctrl+C to stop

2025-10-28 10:30:15 - INFO - Scanning folder: /home/user/documents
2025-10-28 10:30:15 - INFO - Found 2 new recent Excel file(s):
2025-10-28 10:30:15 - INFO -   - sales_report.xlsx
    Path: /home/user/documents/sales_report.xlsx
    Modified: 2025-10-28 09:15:30 (1.2 hours ago)
    Size: 2.34 MB
2025-10-28 10:30:15 - INFO -   - budget_2025.xlsm
    Path: /home/user/documents/budget_2025.xlsm
    Modified: 2025-10-27 14:22:10 (20.1 hours ago)
    Size: 1.87 MB
2025-10-28 10:30:15 - INFO - Next check in 60 seconds...
```

## Project Structure

```
GenAIeltCode/
├── generate_elt.py           # Main ELT code generator script
├── snowflake_connector.py    # Snowflake connection with key pair auth
├── excel_parser.py            # Excel mapping document parser
├── elt_generator.py           # ELT SQL code generator
├── excel_monitor.py           # Excel file monitoring utility
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── EXCEL_TEMPLATE_GUIDE.md   # Excel mapping template documentation
├── README.md                 # This file
└── examples/
    ├── create_sample_mapping.py  # Sample mapping creator
    └── sample_mapping.xlsx       # Example mapping document
```

## Snowflake Authentication Setup

This project uses key pair authentication for secure Snowflake connections.

### 1. Generate Key Pair

```bash
# Generate private key
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out rsa_key.p8 -nocrypt

# Generate public key
openssl rsa -in rsa_key.p8 -pubout -out rsa_key.pub
```

### 2. Assign Public Key to Snowflake User

```sql
-- In Snowflake, run:
ALTER USER myuser SET RSA_PUBLIC_KEY='MIIBIjANBgkqhki...';
```

Copy the public key content (without header/footer) and assign it to your Snowflake user.

### 3. Configure Application

Update `.env` with the path to your private key:
```bash
SNOWFLAKE_PRIVATE_KEY_PATH=/path/to/rsa_key.p8
```

## Excel Mapping Document

Your Excel mapping documents define how data flows from source to target tables.

### Basic Structure

**Mapping Sheet** - Column mappings:
- Target Column: Destination column name
- Source Table: Source table alias (for multi-source mappings)
- Source Column: Source column name
- Transformation: Optional SQL transformation
- Data Type: Target data type
- Is Key: Y/N for key columns
- Is Nullable: Y/N for nullable columns

**Config Sheet** (Optional) - Table configuration:
- Target Database, Schema, Table
- Load Type (FULL, INCREMENTAL, MERGE, SCD2)
- Source table definitions

See [EXCEL_TEMPLATE_GUIDE.md](EXCEL_TEMPLATE_GUIDE.md) for complete documentation.

### Example Mapping

| Target Column | Source Table | Source Column | Transformation | Is Key |
|--------------|--------------|---------------|----------------|--------|
| CUSTOMER_ID | SRC | CUST_ID | | Y |
| CUSTOMER_NAME | SRC | CUST_NAME | UPPER(TRIM(SRC.CUST_NAME)) | N |
| EMAIL | SRC | EMAIL_ADDR | LOWER(SRC.EMAIL_ADDR) | N |

## Load Strategies

### FULL Load
Complete table reload. Optionally truncates target table first.
```sql
INSERT INTO target_table (columns...)
SELECT columns... FROM source_table;
```

### INCREMENTAL Load
Inserts only new records based on key columns.
```sql
INSERT INTO target_table (columns...)
SELECT columns... FROM source_table
WHERE NOT EXISTS (SELECT 1 FROM target_table WHERE key_match);
```

### MERGE Load
Updates existing records and inserts new ones.
```sql
MERGE INTO target_table
USING source_table
ON key_match
WHEN MATCHED THEN UPDATE ...
WHEN NOT MATCHED THEN INSERT ...;
```

### SCD2 Load
Slowly Changing Dimension Type 2 with history tracking.
- Expires changed records (IS_CURRENT = FALSE)
- Inserts new versions with current timestamp

## How It Works

### ELT Code Generator Flow

1. **Parse Excel**: Reads mapping document to extract table and column mappings
2. **Connect to Snowflake**: Establishes secure connection using key pair authentication
3. **Validate Tables**: Verifies source and target tables exist in Snowflake
4. **Retrieve DDL**: Fetches table schemas, data types, and primary keys
5. **Generate SQL**: Creates ELT code based on load strategy (FULL, INCREMENTAL, MERGE, SCD2)
6. **Output**: Writes SQL to file or console

### Excel File Monitor Flow

1. **File Discovery**: Recursively scans the specified folder and all subdirectories
2. **Excel Detection**: Identifies files with Excel extensions (.xlsx, .xls, .xlsm, .xlsb)
3. **Time Check**: Compares file modification time against the 24-hour threshold
4. **Change Tracking**: Monitors which files are new or have aged out of the 24-hour window
5. **Reporting**: Logs detailed information about discovered files

## Use Cases

### ELT Code Generator
- Automate ELT code creation from business-analyst-created Excel mappings
- Standardize data loading patterns across your organization
- Reduce manual SQL coding errors and time
- Generate code for migrating from legacy systems to Snowflake
- Create consistent data warehouse loading processes
- Document data lineage through Excel mapping files

### Excel File Monitor
- Track recently modified spreadsheets in a shared folder
- Monitor data pipeline outputs for fresh Excel reports
- Audit recent changes to financial documents
- Identify active work files in large document repositories
- Automate downstream processing of new Excel files

## Stopping the Monitor

Press `Ctrl+C` to stop the continuous monitoring gracefully.

## Examples

### Create a Sample Mapping

```bash
cd examples
python create_sample_mapping.py
```

This creates `sample_mapping.xlsx` with example customer data mappings.

### Generate ELT Code

```bash
python generate_elt.py examples/sample_mapping.xlsx -o customer_elt.sql
```

## Troubleshooting

### ELT Code Generator

**Error: "Failed to connect to Snowflake"**
- Verify your account identifier is correct
- Ensure the private key file exists and is readable
- Check that the public key is assigned to your Snowflake user
- Verify network connectivity to Snowflake

**Error: "Table does not exist"**
- Confirm table names in Excel match actual Snowflake objects
- Check database and schema names are correct
- Verify your user has permissions to access the tables
- Use `--validate-only` flag to check table existence

**Empty or incorrect SQL generated**
- Review Excel mapping document structure
- Ensure column names match actual table columns
- Check that transformations are valid SQL
- Enable verbose logging with `-v` flag

### Excel File Monitor

**Error: "Folder does not exist"**
- Verify the folder path is correct
- Use absolute paths to avoid confusion

**No files found**
- Ensure Excel files exist in the folder or subdirectories
- Verify files were actually modified within the last 24 hours
- Check file permissions (the script needs read access)

**Permission errors**
- Ensure you have read permissions for the target folder
- Run with appropriate user privileges

## Security Considerations

- **Private Keys**: Never commit private key files to version control
- **Environment Files**: The `.env` file is excluded from git - never commit credentials
- **Key Rotation**: Regularly rotate your Snowflake key pairs
- **Least Privilege**: Use Snowflake roles with minimal required permissions
- **Audit Logging**: Enable Snowflake audit logging for compliance

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

### Development Setup

```bash
# Clone the repository
git clone <repository-url>
cd GenAIeltCode

# Install dependencies
pip install -r requirements.txt

# Set up pre-commit hooks (optional)
# pip install pre-commit
# pre-commit install
```

## License

This project is provided as-is for generating ELT code and monitoring Excel files.

## Support

For issues, questions, or contributions, please open an issue on GitHub.
