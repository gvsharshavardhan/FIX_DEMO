#!/usr/bin/env python3
"""
DuckDB validation queries for FX trading data consistency.
Generates PASS/FAIL reports based on validation rules.
"""

import duckdb
from pathlib import Path
from typing import List, Dict
from datetime import datetime
import json


class ValidationEngine:
    """Run SQL validations on Parquet data using DuckDB."""

    def __init__(self, parquet_path: Path):
        """Initialize validation engine with data path."""
        self.parquet_path = parquet_path
        self.con = duckdb.connect()
        self.results: List[Dict] = []

        # Register Parquet file as a table
        self.con.execute(f"""
            CREATE TABLE fix_data AS 
            SELECT * FROM read_parquet('{self.parquet_path}')
        """)

    def run_validation(self, name: str, query: str, expected_result: str = "PASS") -> Dict:
        """Run a single validation query and record result."""
        try:
            result = self.con.execute(query).fetchall()

            # Check if validation passed
            # Typically, validations return 0 rows on PASS, or count > 0 on FAIL
            passed = len(result) == 0

            # Some validations might return a count or boolean
            if len(result) > 0 and len(result[0]) > 0:
                first_val = result[0][0]
                if isinstance(first_val, (int, float)):
                    passed = first_val == 0

            status = "PASS" if passed else "FAIL"

            validation_result = {
                "validation_name": name,
                "status": status,
                "query": query,
                "result_count": len(result),
                "result_details": str(result[:10]) if result else "No issues found",
                "timestamp": datetime.now().isoformat(),
            }

            self.results.append(validation_result)
            return validation_result

        except Exception as e:
            validation_result = {
                "validation_name": name,
                "status": "ERROR",
                "query": query,
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }
            self.results.append(validation_result)
            return validation_result

    def validate_all(self) -> List[Dict]:
        """Run all predefined validations."""
        validations = [
            # Validation 1: All orders must have required fields
            {
                "name": "Required Fields Present",
                "query": """
                    SELECT COUNT(*) as missing_fields
                    FROM fix_data
                    WHERE MessageType = 'NewOrderSingle'
                    AND (ClOrdID IS NULL 
                         OR Symbol IS NULL 
                         OR Side IS NULL 
                         OR OrderQty IS NULL)
                """,
            },

            # Validation 2: No duplicate ClOrdIDs for new orders
            {
                "name": "No Duplicate ClOrdIDs",
                "query": """
                    SELECT ClOrdID, COUNT(*) as count
                    FROM fix_data
                    WHERE MessageType = 'NewOrderSingle'
                    GROUP BY ClOrdID
                    HAVING COUNT(*) > 1
                """,
            },

            # Validation 3: Order quantities must be positive
            {
                "name": "Positive Order Quantities",
                "query": """
                    SELECT ClOrdID, OrderQty
                    FROM fix_data
                    WHERE MessageType IN ('NewOrderSingle', 'OrderCancelReplaceRequest')
                    AND (OrderQty IS NULL OR OrderQty <= 0)
                """,
            },

            # Validation 4: Limit orders must have price
            {
                "name": "Limit Orders Have Price",
                "query": """
                    SELECT ClOrdID, OrdType, Price
                    FROM fix_data
                    WHERE MessageType = 'NewOrderSingle'
                    AND OrdType = '2'  -- Limit order
                    AND (Price IS NULL OR Price <= 0)
                """,
            },

            # Validation 5: Cancel/Replace must reference existing order
            {
                "name": "Cancel/Replace References Valid Order",
                "query": """
                    SELECT cr.ClOrdID, cr.OrigClOrdID
                    FROM fix_data cr
                    WHERE cr.MessageType IN ('OrderCancelRequest', 'OrderCancelReplaceRequest')
                    AND cr.OrigClOrdID NOT IN (
                        SELECT ClOrdID 
                        FROM fix_data 
                        WHERE MessageType = 'NewOrderSingle'
                    )
                """,
            },

            # Validation 6: Execution reports must have valid quantities
            {
                "name": "Execution Report Quantities Valid",
                "query": """
                    SELECT ClOrdID, OrderQty, CumQty
                    FROM fix_data
                    WHERE MessageType = 'ExecutionReport'
                    AND (CumQty IS NULL 
                         OR OrderQty IS NULL 
                         OR CumQty > OrderQty
                         OR CumQty < 0)
                """,
            },

            # Validation 7: All messages must have timestamp
            {
                "name": "All Messages Have Timestamp",
                "query": """
                    SELECT ClOrdID, Timestamp, SendingTime
                    FROM fix_data
                    WHERE Timestamp IS NULL AND SendingTime IS NULL
                """,
            },

            # Validation 8: Symbol format validation (should be XXX/YYY)
            {
                "name": "Valid Symbol Format",
                "query": """
                    SELECT ClOrdID, Symbol
                    FROM fix_data
                    WHERE MessageType = 'NewOrderSingle'
                    AND Symbol NOT LIKE '%/%'
                """,
            },

            # Validation 9: Side must be valid (1=Buy, 2=Sell)
            {
                "name": "Valid Side Values",
                "query": """
                    SELECT ClOrdID, Side
                    FROM fix_data
                    WHERE MessageType = 'NewOrderSingle'
                    AND Side NOT IN ('1', '2')
                """,
            },

            # Validation 10: Message sequence consistency
            {
                "name": "Message Sequence Consistency",
                "query": """
                    SELECT SenderCompID, COUNT(DISTINCT MsgSeqNum) as unique_seqs, COUNT(*) as total_msgs
                    FROM fix_data
                    WHERE MsgSeqNum IS NOT NULL
                    GROUP BY SenderCompID
                    HAVING COUNT(DISTINCT MsgSeqNum) != COUNT(*)
                """,
            },
        ]

        for validation in validations:
            self.run_validation(validation["name"], validation["query"])

        return self.results

    def generate_report(self, output_path: Path) -> None:
        """Generate a human-readable validation report."""
        if not self.results:
            print("No validation results to report")
            return

        total = len(self.results)
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = sum(1 for r in self.results if r["status"] == "FAIL")
        errors = sum(1 for r in self.results if r["status"] == "ERROR")

        report_lines = [
            "=" * 80,
            "FX TRADING DATA VALIDATION REPORT",
            "=" * 80,
            f"Generated: {datetime.now().isoformat()}",
            f"Data Source: {self.parquet_path}",
            "",
            f"Summary: {passed}/{total} PASSED, {failed} FAILED, {errors} ERROR(S)",
            "",
            "-" * 80,
            "",
        ]

        for i, result in enumerate(self.results, 1):
            status_symbol = {
                "PASS": "✓",
                "FAIL": "✗",
                "ERROR": "⚠",
            }.get(result["status"], "?")

            report_lines.append(
                f"{i}. {status_symbol} {result['validation_name']}: {result['status']}"
            )

            if result["status"] != "PASS":
                if "error" in result:
                    report_lines.append(f"   Error: {result['error']}")
                else:
                    report_lines.append(f"   Issues Found: {result['result_count']}")
                    if result.get("result_details"):
                        details = result["result_details"][:200]  # Truncate long details
                        report_lines.append(f"   Details: {details}")

            report_lines.append("")

        report_lines.extend([
            "-" * 80,
            "",
            "END OF REPORT",
            "=" * 80,
        ])

        report_text = "\n".join(report_lines)

        # Write to file
        with open(output_path, 'w') as f:
            f.write(report_text)

        print(f"\nValidation Report Generated: {output_path}")
        print(f"Summary: {passed}/{total} PASSED, {failed} FAILED, {errors} ERROR(S)")

        # Also write JSON for programmatic access
        json_path = output_path.with_suffix('.json')
        with open(json_path, 'w') as f:
            json.dump({
                "summary": {
                    "total": total,
                    "passed": passed,
                    "failed": failed,
                    "errors": errors,
                },
                "validations": self.results,
            }, f, indent=2)

        print(f"JSON Report Generated: {json_path}")

    def close(self):
        """Close DuckDB connection."""
        if self.con:
            self.con.close()


def main():
    """CLI entry point for validation."""
    import argparse

    parser = argparse.ArgumentParser(description="Validate FIX data with DuckDB")
    parser.add_argument(
        "parquet_file", type=str,
        help="Input Parquet file path"
    )
    parser.add_argument(
        "--output", "-o", type=str, default="validation_report.txt",
        help="Output report file path (default: validation_report.txt)"
    )

    args = parser.parse_args()

    engine = ValidationEngine(Path(args.parquet_file))

    try:
        print(f"Running validations on {args.parquet_file}...")
        engine.validate_all()
        engine.generate_report(Path(args.output))
    finally:
        engine.close()


if __name__ == "__main__":
    main()

