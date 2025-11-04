#!/usr/bin/env python3
"""
FIX log parser that converts FIX messages into structured Parquet tables.
Uses pandas and polars for data processing.
"""

import re
from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
import polars as pl


class FIXParser:
    """Parse FIX messages from log files into structured dataframes."""

    def __init__(self):
        """Initialize parser with FIX tag definitions."""
        # Common FIX tags we care about
        self.fix_tags = {
            '8': 'BeginString',
            '9': 'BodyLength',
            '35': 'MsgType',
            '49': 'SenderCompID',
            '56': 'TargetCompID',
            '34': 'MsgSeqNum',
            '52': 'SendingTime',
            '11': 'ClOrdID',
            '41': 'OrigClOrdID',
            '55': 'Symbol',
            '54': 'Side',
            '38': 'OrderQty',
            '40': 'OrdType',
            '44': 'Price',
            '59': 'TimeInForce',
            '17': 'ExecID',
            '37': 'OrderID',
            '14': 'CumQty',
            '6': 'AvgPx',
            '150': 'ExecType',
            '39': 'OrdStatus',
            '10': 'CheckSum',
        }

        self.msg_type_map = {
            'D': 'NewOrderSingle',
            'F': 'OrderCancelRequest',
            'G': 'OrderCancelReplaceRequest',
            '8': 'ExecutionReport',
        }

    def parse_fix_message(self, fix_string: str) -> Dict[str, str]:
        """Parse a single FIX message string into a dictionary."""
        # Split by | or SOH character (ASCII 1)
        fields = re.split(r'[|\x01]', fix_string.strip())

        parsed = {}
        for field in fields:
            if '=' in field:
                tag, value = field.split('=', 1)
                tag_name = self.fix_tags.get(tag, f'Tag{tag}')
                parsed[tag_name] = value

        return parsed

    def parse_log_file(self, log_path: Path) -> pd.DataFrame:
        """Parse entire log file into a pandas DataFrame."""
        records = []

        with open(log_path, 'r') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue

                # Split timestamp and FIX message
                parts = line.split('|', 1)
                if len(parts) != 2:
                    continue

                timestamp, fix_msg = parts

                try:
                    parsed = self.parse_fix_message(fix_msg)
                    parsed['Timestamp'] = timestamp
                    parsed['LineNumber'] = line_num
                    parsed['RawMessage'] = fix_msg

                    # Map message type
                    msg_type_code = parsed.get('MsgType', '')
                    parsed['MessageType'] = self.msg_type_map.get(msg_type_code, 'Unknown')

                    records.append(parsed)
                except Exception as e:
                    print(f"Warning: Failed to parse line {line_num}: {e}")
                    continue

        if not records:
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(records)

        # Type conversions
        numeric_cols = ['BodyLength', 'MsgSeqNum', 'OrderQty', 'Price', 'CumQty', 'AvgPx']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # Convert timestamp
        if 'SendingTime' in df.columns:
            df['SendingTime'] = pd.to_datetime(
                df['SendingTime'],
                format='%Y%m%d-%H:%M:%S.%f',
                errors='coerce'
            )

        if 'Timestamp' in df.columns:
            df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')

        return df

    def save_to_parquet(self, df: pd.DataFrame, output_path: Path) -> None:
        """Save DataFrame to Parquet format."""
        if df.empty:
            print("Warning: Empty DataFrame, creating empty Parquet file")
            pd.DataFrame().to_parquet(output_path)
            return

        df.to_parquet(output_path, index=False, engine='pyarrow')
        print(f"Saved {len(df)} records to {output_path}")

    def load_to_polars(self, parquet_path: Path) -> pl.DataFrame:
        """Load Parquet file into Polars DataFrame."""
        return pl.read_parquet(parquet_path)


def main():
    """CLI entry point for FIX log parsing."""
    import argparse

    parser = argparse.ArgumentParser(description="Parse FIX logs to Parquet")
    parser.add_argument(
        "input_log", type=str,
        help="Input FIX log file path"
    )
    parser.add_argument(
        "--output", "-o", type=str, default="fix_data.parquet",
        help="Output Parquet file path (default: fix_data.parquet)"
    )

    args = parser.parse_args()

    fix_parser = FIXParser()

    # Parse log file
    print(f"Parsing {args.input_log}...")
    df = fix_parser.parse_log_file(Path(args.input_log))

    # Save to Parquet
    fix_parser.save_to_parquet(df, Path(args.output))

    # Display summary
    print(f"\nParsed {len(df)} messages")
    if not df.empty:
        print(f"Message types: {df['MessageType'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()

