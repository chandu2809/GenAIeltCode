#!/usr/bin/env python3
"""
Excel File Monitor
Continuously monitors a folder for Excel documents modified within the past 24 hours.
"""

import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Set
import argparse
import logging


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class ExcelMonitor:
    """Monitor for Excel files modified within the past 24 hours."""

    # Supported Excel file extensions
    EXCEL_EXTENSIONS = {'.xlsx', '.xls', '.xlsm', '.xlsb'}

    def __init__(self, folder_path: str, check_interval: int = 60):
        """
        Initialize the Excel monitor.

        Args:
            folder_path: Path to the folder to monitor
            check_interval: Time in seconds between checks (default: 60)
        """
        self.folder_path = Path(folder_path)
        self.check_interval = check_interval
        self.tracked_files: Set[str] = set()

        if not self.folder_path.exists():
            raise ValueError(f"Folder does not exist: {folder_path}")

        if not self.folder_path.is_dir():
            raise ValueError(f"Path is not a directory: {folder_path}")

    def is_excel_file(self, file_path: Path) -> bool:
        """Check if a file is an Excel document."""
        return file_path.suffix.lower() in self.EXCEL_EXTENSIONS

    def is_modified_recently(self, file_path: Path, hours: int = 24) -> bool:
        """
        Check if a file was modified within the specified number of hours.

        Args:
            file_path: Path to the file to check
            hours: Number of hours to look back (default: 24)

        Returns:
            True if file was modified within the specified time period
        """
        try:
            modification_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            time_threshold = datetime.now() - timedelta(hours=hours)
            return modification_time > time_threshold
        except OSError as e:
            logger.error(f"Error checking modification time for {file_path}: {e}")
            return False

    def find_recent_excel_files(self) -> List[Path]:
        """
        Find all Excel files modified within the past 24 hours.

        Returns:
            List of Path objects for recent Excel files
        """
        recent_files = []

        try:
            # Search recursively through all subdirectories
            for file_path in self.folder_path.rglob('*'):
                if file_path.is_file() and self.is_excel_file(file_path):
                    if self.is_modified_recently(file_path):
                        recent_files.append(file_path)
        except Exception as e:
            logger.error(f"Error scanning folder: {e}")

        return sorted(recent_files, key=lambda x: x.stat().st_mtime, reverse=True)

    def format_file_info(self, file_path: Path) -> str:
        """
        Format file information for display.

        Args:
            file_path: Path to the file

        Returns:
            Formatted string with file information
        """
        try:
            stat_info = file_path.stat()
            mod_time = datetime.fromtimestamp(stat_info.st_mtime)
            size_mb = stat_info.st_size / (1024 * 1024)

            time_ago = datetime.now() - mod_time
            hours_ago = time_ago.total_seconds() / 3600

            return (f"  - {file_path.name}\n"
                   f"    Path: {file_path}\n"
                   f"    Modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')} "
                   f"({hours_ago:.1f} hours ago)\n"
                   f"    Size: {size_mb:.2f} MB")
        except Exception as e:
            return f"  - {file_path.name} (Error getting info: {e})"

    def check_for_changes(self, current_files: Set[str]) -> tuple[Set[str], Set[str]]:
        """
        Check for new or removed files.

        Args:
            current_files: Set of current file paths

        Returns:
            Tuple of (new_files, removed_files)
        """
        new_files = current_files - self.tracked_files
        removed_files = self.tracked_files - current_files
        return new_files, removed_files

    def run_once(self) -> None:
        """Run a single check for recent Excel files."""
        logger.info(f"Scanning folder: {self.folder_path}")

        recent_files = self.find_recent_excel_files()
        current_file_set = {str(f) for f in recent_files}

        # Check for changes since last scan
        new_files, removed_files = self.check_for_changes(current_file_set)

        # Report new files
        if new_files:
            logger.info(f"Found {len(new_files)} new recent Excel file(s):")
            for file_str in new_files:
                logger.info(self.format_file_info(Path(file_str)))

        # Report files that are no longer recent
        if removed_files:
            logger.info(f"{len(removed_files)} file(s) no longer modified within 24 hours:")
            for file_str in removed_files:
                logger.info(f"  - {Path(file_str).name}")

        # Report summary
        if not new_files and not removed_files and recent_files:
            logger.info(f"No changes. Still tracking {len(recent_files)} recent Excel file(s)")
        elif not recent_files:
            logger.info("No Excel files modified within the past 24 hours")

        # Update tracked files
        self.tracked_files = current_file_set

    def run_continuous(self) -> None:
        """Run the monitor continuously."""
        logger.info(f"Starting Excel monitor on folder: {self.folder_path}")
        logger.info(f"Check interval: {self.check_interval} seconds")
        logger.info(f"Monitoring for files modified within the past 24 hours")
        logger.info("Press Ctrl+C to stop\n")

        try:
            while True:
                self.run_once()
                logger.info(f"Next check in {self.check_interval} seconds...\n")
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            logger.info("\nMonitor stopped by user")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise


def main():
    """Main entry point for the Excel monitor."""
    parser = argparse.ArgumentParser(
        description='Monitor a folder for Excel documents modified within the past 24 hours.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Monitor current directory, check every 60 seconds (default)
  python excel_monitor.py .

  # Monitor specific folder, check every 5 minutes
  python excel_monitor.py /path/to/folder --interval 300

  # Run a single check without continuous monitoring
  python excel_monitor.py /path/to/folder --once
        """
    )

    parser.add_argument(
        'folder',
        help='Path to the folder to monitor'
    )

    parser.add_argument(
        '-i', '--interval',
        type=int,
        default=60,
        help='Check interval in seconds (default: 60)'
    )

    parser.add_argument(
        '--once',
        action='store_true',
        help='Run once and exit (do not monitor continuously)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logger.setLevel(logging.DEBUG)

    try:
        monitor = ExcelMonitor(args.folder, args.interval)

        if args.once:
            monitor.run_once()
        else:
            monitor.run_continuous()

    except KeyboardInterrupt:
        logger.info("Exiting...")
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
