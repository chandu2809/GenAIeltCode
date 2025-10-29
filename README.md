# Excel to SQL Pipeline

An intelligent Python pipeline that converts Excel mapping documents with pseudo-code transformations into ANSI SQL using Claude AI.

## Overview

This pipeline automates the conversion of data transformation logic from natural language/pseudo-code (in Excel) to production-ready ANSI SQL code. Perfect for data engineers, analysts, and ETL developers who want to document transformations in plain English and automatically generate SQL.

## Features

### Core Capabilities
- **Excel Mapping Parser**: Reads structured Excel documents with transformation specifications
- **AI-Powered Conversion**: Uses Claude AI to convert pseudo-code to ANSI SQL
- **Automatic Monitoring**: Watches folders for new/modified Excel files and processes them automatically
- **Multiple Output Formats**: Generates SQL scripts, Excel reports, and CSV summaries
- **Batch Processing**: Process single files or monitor folders continuously
- **Error Handling**: Robust error handling with detailed logging and status tracking

### Supported Transformations
- String operations (concatenation, extraction, cleaning, case conversion)
- Date/time operations (extraction, calculations, formatting)
- Conditional logic (CASE statements)
- Mathematical calculations
- Type conversions
- Boolean flags
- Custom logic via natural language descriptions

## Requirements

- Python 3.7 or higher
- Anthropic API key (for Claude)
- Dependencies listed in `requirements.txt`

## Installation

### 1. Clone the repository
```bash
git clone <repository-url>
cd GenAIeltCode
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up your Anthropic API key

Create a `.env` file in the project root:
```bash
echo "ANTHROPIC_API_KEY=your_api_key_here" > .env
```

Or set it as an environment variable:
```bash
export ANTHROPIC_API_KEY='your_api_key_here'
```

## Quick Start

### 1. Create an example Excel mapping document
```bash
python create_example_mapping.py
```

This creates `example_mapping.xlsx` with sample transformations.

### 2. Process the example file
```bash
python pipeline.py . --verbose
```

This will:
- Find the Excel file in the current directory
- Parse the mapping rules
- Convert pseudo-code to SQL using Claude
- Generate output files in the `output/` folder

## Excel Mapping Document Format

Your Excel file should have a sheet named **"Mappings"** with these columns:

| Column Name | Description | Required |
|-------------|-------------|----------|
| Source Table | Name of the source table | Yes |
| Source Column(s) | Source column name(s), comma-separated if multiple | Yes |
| Target Table | Name of the target/destination table | Yes |
| Target Column | Name of the target column | Yes |
| Transformation Type | Type of transformation (e.g., "Concatenation", "Date Extraction") | Yes |
| Transformation Logic (Pseudo Code) | Natural language description of the transformation | Yes |
| Description | Optional description/notes | No |

### Example Rows

| Source Table | Source Column(s) | Target Table | Target Column | Transformation Type | Transformation Logic (Pseudo Code) |
|--------------|------------------|--------------|---------------|---------------------|-------------------------------------|
| customers | first_name, last_name | customer_summary | full_name | Concatenation | Combine first_name and last_name with a space in between |
| orders | order_date | order_summary | order_year | Date Extraction | Extract the year from order_date |
| products | price, currency | product_catalog | price_usd | Conditional Calculation | If currency is not USD, multiply price by exchange_rate, otherwise use price as-is |

## Usage

### Process a Single File

```bash
python sql_generator.py path/to/mapping.xlsx
```

### Process with Custom Output Directory

```bash
python sql_generator.py path/to/mapping.xlsx --output-dir /path/to/output
```

### Continuous Monitoring Mode

Monitor a folder and automatically process new Excel files:

```bash
python pipeline.py /path/to/excel/folder --continuous
```

### Process All Existing Files on Startup

```bash
python pipeline.py /path/to/excel/folder --continuous --process-all
```

### Command-Line Options

#### pipeline.py
```
Usage: pipeline.py [OPTIONS] FOLDER

Arguments:
  folder                Folder to monitor for Excel mapping documents

Options:
  --output PATH         Output folder for generated SQL files
  --sheet TEXT          Sheet name containing mappings (default: Mappings)
  --model TEXT          Claude model to use (default: claude-sonnet-4-20250514)
  --continuous          Run in continuous monitoring mode
  --process-all         Process all existing files on startup
  --interval SECONDS    Check interval for continuous mode (default: 60)
  --verbose            Enable verbose logging
  -h, --help           Show help message
```

#### sql_generator.py
```
Usage: sql_generator.py [OPTIONS] EXCEL_FILE

Arguments:
  excel_file           Path to Excel mapping document

Options:
  --output-dir PATH    Output directory (default: same as input)
  --sheet TEXT         Sheet name (default: Mappings)
  --model TEXT         Claude model to use
  -h, --help          Show help message
```

## Output Files

For each processed Excel file, the pipeline generates three output files:

### 1. SQL Script (`*_transformations_*.sql`)
Complete SQL with all transformations organized by target table:
```sql
-- ========================================
-- Target Table: customer_summary
-- ========================================

SELECT
  -- Concatenation: first_name, last_name -> full_name
  CONCAT(first_name, ' ', last_name) AS full_name,

  -- String Extraction: email -> email_domain
  SUBSTRING(email, POSITION('@' IN email) + 1) AS email_domain

FROM customers
```

### 2. Excel Report (`*_results_*.xlsx`)
Detailed Excel file with:
- All original mapping information
- Generated SQL for each transformation
- Status (Success/Failed)
- Row numbers for easy reference

### 3. CSV Summary (`*_summary_*.csv`)
Machine-readable summary with all mappings and generated SQL.

## Project Structure

```
GenAIeltCode/
├── pipeline.py                    # Main pipeline orchestrator
├── sql_generator.py               # SQL generation logic
├── excel_parser.py                # Excel document parser
├── claude_sql_converter.py        # Claude AI integration
├── excel_monitor.py               # File monitoring utility
├── create_example_mapping.py      # Example document generator
├── requirements.txt               # Python dependencies
├── .env                          # API keys (create this)
├── README.md                     # This file
└── output/                       # Generated files (created automatically)
```

## Module Documentation

### excel_parser.py
Parses Excel mapping documents into structured `MappingRule` objects.

**Key Class**: `ExcelMappingParser`
- Flexible column name matching (handles variations)
- Data validation
- Detailed error reporting

### claude_sql_converter.py
Converts pseudo-code to ANSI SQL using Claude AI.

**Key Class**: `ClaudeSQLConverter`
- Structured prompting for consistent SQL generation
- Batch processing support
- Error handling and retry logic

### sql_generator.py
Orchestrates the complete conversion process.

**Key Class**: `SQLGenerator`
- Combines parsing and conversion
- Generates multiple output formats
- Progress tracking and logging

### pipeline.py
End-to-end pipeline with monitoring capabilities.

**Key Class**: `ExcelSQLPipeline`
- File monitoring integration
- Continuous processing mode
- Duplicate prevention

## Examples

### Example 1: One-Time Conversion

```bash
# Create example mapping
python create_example_mapping.py --output my_mappings.xlsx

# Process it
python sql_generator.py my_mappings.xlsx

# Check the output folder for results
ls output/
```

### Example 2: Continuous Monitoring

```bash
# Start monitoring a folder
python pipeline.py /data/mappings --continuous --interval 30

# The pipeline will automatically process any Excel files
# modified in the last 24 hours, checking every 30 seconds
```

### Example 3: Custom Sheet Name

If your mappings are in a sheet named "Transformations":

```bash
python sql_generator.py mappings.xlsx --sheet Transformations
```

## Advanced Usage

### Using Different Claude Models

```bash
python pipeline.py /path/to/folder --model claude-opus-4-20250514
```

### Verbose Logging

```bash
python pipeline.py /path/to/folder --verbose
```

This provides detailed debugging information including:
- API calls to Claude
- SQL generation steps
- File processing details

### Environment Variables

You can configure the pipeline using environment variables:

```bash
# Required
export ANTHROPIC_API_KEY='your_api_key'

# Optional (with defaults shown)
export CLAUDE_MODEL='claude-sonnet-4-20250514'
```

## Troubleshooting

### API Key Issues

**Error**: "ANTHROPIC_API_KEY not found"

**Solution**: Ensure your API key is set:
```bash
# Option 1: Environment variable
export ANTHROPIC_API_KEY='your_key'

# Option 2: .env file
echo "ANTHROPIC_API_KEY=your_key" > .env
```

### Excel Format Issues

**Error**: "Missing required columns"

**Solution**: Verify your Excel has these required columns:
- Source Table
- Source Column(s)
- Target Table
- Target Column
- Transformation Type
- Transformation Logic (Pseudo Code)

Column names are case-insensitive and flexible (e.g., "Source Table" = "source_table" = "src_table").

### No Files Found

**Issue**: Pipeline doesn't find Excel files

**Solution**:
- Verify files have Excel extensions (.xlsx, .xls, .xlsm, .xlsb)
- Check files were modified within the last 24 hours
- Use `--verbose` flag to see scan details

### SQL Generation Failures

**Issue**: Some transformations fail to convert

**Solution**:
- Check the Excel report for error details
- Ensure pseudo-code is clear and unambiguous
- Complex transformations may need more detailed descriptions
- Check Claude API status and rate limits

## Best Practices

### Writing Pseudo-Code

**Good Examples**:
- "Combine first_name and last_name with a space"
- "Extract year from order_date"
- "Convert price to uppercase"
- "If status equals 'active' return 1, else return 0"

**Avoid**:
- Vague descriptions: "Process the name"
- Platform-specific syntax: "Use SQL Server's DATEPART"
- Ambiguous logic: "Calculate the value"

### Performance Tips

1. **Batch Processing**: Process multiple mappings in one Excel file rather than many small files
2. **Monitoring Interval**: Use longer intervals (60-300s) for continuous monitoring to reduce API calls
3. **Sheet Organization**: Keep all related mappings in a single sheet

### Security

- **Never commit `.env` files** to version control
- Store API keys securely
- Review generated SQL before executing in production
- Use least-privilege database accounts for testing

## Use Cases

1. **ETL Documentation**: Document transformations in Excel, generate SQL automatically
2. **Data Migration**: Specify field mappings for system migrations
3. **Reporting**: Define calculated fields in plain English
4. **Data Warehousing**: Create transformation logic for dimensional models
5. **Team Collaboration**: Non-technical stakeholders define logic, pipeline generates SQL

## Contributing

Contributions are welcome! Areas for improvement:

- Additional output formats (DDL, dbt models, etc.)
- Support for more complex transformations
- Integration with data catalogs
- SQL validation and testing
- Performance optimizations

## License

This project is provided as-is for converting Excel mappings to SQL.

## Support

For issues, questions, or feature requests, please open an issue in the repository.

---

**Built with Claude AI** - Transforming natural language into production-ready SQL.
