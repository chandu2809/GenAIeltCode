# Excel File Monitor

A Python utility that continuously monitors a folder for Excel documents modified within the past 24 hours.

## Features

- Monitors a specified folder and all its subdirectories
- Detects Excel files (.xlsx, .xls, .xlsm, .xlsb) modified within the past 24 hours
- Runs continuously with configurable check intervals
- Reports new files and files that are no longer "recent"
- Displays detailed file information (path, modification time, size)
- Supports single-run mode for one-time checks

## Requirements

- Python 3.7 or higher
- No external dependencies (uses only Python standard library)

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd GenAIeltCode
```

2. Make the script executable (optional):
```bash
chmod +x excel_monitor.py
```

## Usage

### Basic Usage

Monitor the current directory:
```bash
python excel_monitor.py .
```

Monitor a specific folder:
```bash
python excel_monitor.py /path/to/folder
```

### Advanced Options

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

## How It Works

1. **File Discovery**: Recursively scans the specified folder and all subdirectories
2. **Excel Detection**: Identifies files with Excel extensions (.xlsx, .xls, .xlsm, .xlsb)
3. **Time Check**: Compares file modification time against the 24-hour threshold
4. **Change Tracking**: Monitors which files are new or have aged out of the 24-hour window
5. **Reporting**: Logs detailed information about discovered files

## Use Cases

- Track recently modified spreadsheets in a shared folder
- Monitor data pipeline outputs for fresh Excel reports
- Audit recent changes to financial documents
- Identify active work files in large document repositories
- Automate downstream processing of new Excel files

## Stopping the Monitor

Press `Ctrl+C` to stop the continuous monitoring gracefully.

## Troubleshooting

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

## License

This project is provided as-is for monitoring Excel files.

## Contributing

Feel free to submit issues or pull requests for improvements.
