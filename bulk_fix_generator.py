#!/usr/bin/env python3
"""
Bulk FIX log generator.

Creates multiple FIX 4.4 log files using the existing FIXLogGenerator,
with a configurable number of records per file and number of files.

python /Users/harshavardhan/fx_e2e_automation/bulk_fix_generator.py \
  --records-per-file 25000 \
  --num-files 40 \
  --output-dir /Users/harshavardhan/fx_e2e_automation/generated_logs
"""

from pathlib import Path
from typing import Optional
from datetime import datetime

from fix_generator import FIXLogGenerator


def generate_fix_logs(
    output_dir: Path,
    records_per_file: int = 25000,
    num_files: int = 40,
    seed: int = 42,
    filename_prefix: str = "fix_logs_",
) -> None:
    """Generate multiple FIX log files.

    Args:
        output_dir: Directory where files will be written.
        records_per_file: Number of FIX messages per file.
        num_files: Number of files to generate.
        seed: Base random seed for reproducibility.
        filename_prefix: Prefix for generated filenames.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    for i in range(1, num_files + 1):
        # Vary the seed slightly per file for diversity while maintaining reproducibility
        file_seed = seed + i
        generator = FIXLogGenerator(seed=file_seed)

        filename = f"{filename_prefix}{i:04d}.txt"
        output_path = output_dir / filename

        generator.generate_log_file(num_orders=records_per_file, output_path=output_path)


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate multiple FIX log files using FIXLogGenerator",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--records-per-file",
        "-r",
        type=int,
        default=25000,
        help="Number of FIX messages to generate per file",
    )
    parser.add_argument(
        "--num-files",
        "-n",
        type=int,
        default=40,
        help="Number of files to generate",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=str,
        default="generated_logs",
        help="Directory to write generated log files",
    )
    parser.add_argument(
        "--seed",
        "-s",
        type=int,
        default=42,
        help="Base random seed for reproducibility",
    )
    parser.add_argument(
        "--filename-prefix",
        type=str,
        default="fix_logs_",
        help="Prefix for generated filenames",
    )

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    generate_fix_logs(
        output_dir=output_dir,
        records_per_file=args.records_per_file,
        num_files=args.num_files,
        seed=args.seed,
        filename_prefix=args.filename_prefix,
    )

    print(
        f"Generated {args.num_files} file(s) in '{output_dir}' with {args.records_per_file} records each."
    )


if __name__ == "__main__":
    main()


