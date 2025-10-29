"""
Complete Excel to SQL Pipeline

This is the main pipeline script that:
1. Monitors folders for Excel mapping documents
2. Automatically processes new/modified Excel files
3. Converts pseudo code to ANSI SQL using Claude
4. Generates SQL scripts and reports
"""

import logging
import argparse
import time
from pathlib import Path
from typing import Set, Optional
from datetime import datetime

from excel_monitor import ExcelMonitor
from sql_generator import SQLGenerator


logger = logging.getLogger(__name__)


class ExcelSQLPipeline:
    """Main pipeline for monitoring and processing Excel mapping documents."""

    def __init__(
        self,
        watch_folder: Path,
        output_folder: Optional[Path] = None,
        sheet_name: str = "Mappings",
        model: str = "claude-sonnet-4-20250514",
        check_interval: int = 60,
        process_all: bool = False
    ):
        """
        Initialize the pipeline.

        Args:
            watch_folder: Folder to monitor for Excel files
            output_folder: Folder to save outputs (default: same as watch_folder)
            sheet_name: Name of sheet containing mappings
            model: Claude model to use
            check_interval: How often to check for new files (seconds)
            process_all: If True, process all recent files on startup
        """
        self.watch_folder = Path(watch_folder)
        self.output_folder = Path(output_folder) if output_folder else self.watch_folder / "output"
        self.check_interval = check_interval
        self.process_all = process_all

        # Create output folder
        self.output_folder.mkdir(parents=True, exist_ok=True)

        # Initialize components
        self.monitor = ExcelMonitor(
            folder_path=str(self.watch_folder),
            check_interval=check_interval
        )
        self.generator = SQLGenerator(sheet_name=sheet_name, model=model)

        # Track processed files to avoid reprocessing
        self.processed_files: Set[Path] = set()

        logger.info(f"Pipeline initialized:")
        logger.info(f"  Watch folder: {self.watch_folder}")
        logger.info(f"  Output folder: {self.output_folder}")
        logger.info(f"  Sheet name: {sheet_name}")
        logger.info(f"  Model: {model}")
        logger.info(f"  Check interval: {check_interval}s")

    def process_file(self, file_path: Path) -> bool:
        """
        Process a single Excel file.

        Args:
            file_path: Path to Excel file

        Returns:
            True if processing succeeded, False otherwise
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"Processing: {file_path.name}")
        logger.info(f"{'='*80}")

        try:
            mapping_rules = self.generator.process_excel_file(
                excel_path=file_path,
                output_dir=self.output_folder
            )

            success_count = sum(
                1 for r in mapping_rules
                if r.generated_sql and not r.generated_sql.startswith('-- ERROR')
            )

            logger.info(f"\n✓ Processing complete!")
            logger.info(f"  Total rules: {len(mapping_rules)}")
            logger.info(f"  Successful: {success_count}")
            logger.info(f"  Failed: {len(mapping_rules) - success_count}")

            self.processed_files.add(file_path)
            return True

        except Exception as e:
            logger.error(f"✗ Failed to process {file_path.name}: {e}")
            return False

    def run_once(self) -> int:
        """
        Run pipeline once - process all recent Excel files.

        Returns:
            Number of files processed
        """
        logger.info("Scanning for Excel mapping documents...")

        recent_files = self.monitor.find_recent_excel_files()

        if not recent_files:
            logger.info("No recent Excel files found")
            return 0

        logger.info(f"Found {len(recent_files)} recent Excel file(s)")

        processed_count = 0
        for file_path in recent_files:
            file_path = Path(file_path)

            # Skip if already processed (unless process_all is True)
            if not self.process_all and file_path in self.processed_files:
                logger.info(f"Skipping already processed file: {file_path.name}")
                continue

            if self.process_file(file_path):
                processed_count += 1

        return processed_count

    def run_continuous(self):
        """
        Run pipeline in continuous mode - monitor and process files as they appear.
        """
        logger.info("\nStarting continuous monitoring mode...")
        logger.info(f"Press Ctrl+C to stop\n")

        # Process existing files on startup if requested
        if self.process_all:
            logger.info("Processing existing files on startup...")
            self.run_once()

        try:
            while True:
                # Find recent files
                recent_files = self.monitor.find_recent_excel_files()

                # Check for new files
                new_files = [
                    Path(f) for f in recent_files
                    if Path(f) not in self.processed_files
                ]

                if new_files:
                    logger.info(f"\nFound {len(new_files)} new file(s) to process")

                    for file_path in new_files:
                        self.process_file(file_path)

                else:
                    # No new files
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    logger.debug(f"[{timestamp}] No new files - waiting {self.check_interval}s...")

                # Wait before next check
                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            logger.info("\n\nStopping pipeline...")
            logger.info(f"Total files processed: {len(self.processed_files)}")


def main():
    """Main entry point for the pipeline."""
    parser = argparse.ArgumentParser(
        description='Excel to SQL Pipeline - Convert Excel mapping documents to ANSI SQL',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all Excel files in a folder once
  python pipeline.py /path/to/excel/folder

  # Continuous monitoring mode
  python pipeline.py /path/to/excel/folder --continuous

  # Specify output folder and custom sheet name
  python pipeline.py /path/to/excel/folder --output /path/to/output --sheet Mappings

  # Process all files on startup in continuous mode
  python pipeline.py /path/to/excel/folder --continuous --process-all

Environment Variables:
  ANTHROPIC_API_KEY    Your Anthropic API key for Claude
        """
    )

    parser.add_argument(
        'folder',
        type=str,
        help='Folder to monitor for Excel mapping documents'
    )

    parser.add_argument(
        '--output',
        type=str,
        help='Output folder for generated SQL files (default: <folder>/output)'
    )

    parser.add_argument(
        '--sheet',
        type=str,
        default='Mappings',
        help='Sheet name containing mappings (default: Mappings)'
    )

    parser.add_argument(
        '--model',
        type=str,
        default='claude-sonnet-4-20250514',
        help='Claude model to use (default: claude-sonnet-4-20250514)'
    )

    parser.add_argument(
        '--continuous',
        action='store_true',
        help='Run in continuous monitoring mode'
    )

    parser.add_argument(
        '--process-all',
        action='store_true',
        help='Process all existing files on startup (only with --continuous)'
    )

    parser.add_argument(
        '--interval',
        type=int,
        default=60,
        help='Check interval in seconds for continuous mode (default: 60)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Validate folder
    watch_folder = Path(args.folder)
    if not watch_folder.exists():
        logger.error(f"Folder does not exist: {watch_folder}")
        return 1

    if not watch_folder.is_dir():
        logger.error(f"Path is not a folder: {watch_folder}")
        return 1

    # Check for API key
    import os
    from dotenv import load_dotenv
    load_dotenv()

    if not os.getenv('ANTHROPIC_API_KEY'):
        logger.error("ANTHROPIC_API_KEY not found!")
        logger.error("Please set it as an environment variable or in a .env file")
        logger.error("Example: export ANTHROPIC_API_KEY='your_key_here'")
        return 1

    # Create and run pipeline
    try:
        pipeline = ExcelSQLPipeline(
            watch_folder=watch_folder,
            output_folder=args.output,
            sheet_name=args.sheet,
            model=args.model,
            check_interval=args.interval,
            process_all=args.process_all
        )

        if args.continuous:
            pipeline.run_continuous()
        else:
            processed = pipeline.run_once()
            logger.info(f"\nPipeline complete - processed {processed} file(s)")

        return 0

    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
