#!/usr/bin/env python3
"""
End-to-end integration test for FX trading validation platform.
Tests the complete pipeline: generate -> parse -> validate.
"""

import pytest
import tempfile
from pathlib import Path
from fix_generator import FIXLogGenerator
from fix_parser import FIXParser
from validation import ValidationEngine


def test_e2e_pipeline():
    """Test the complete end-to-end pipeline."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # Step 1: Generate FIX logs
        log_file = tmp_path / "test_fix_logs.txt"
        generator = FIXLogGenerator(seed=42)
        generator.generate_log_file(num_orders=50, output_path=log_file)

        assert log_file.exists(), "FIX log file should be created"

        # Step 2: Parse logs to Parquet
        parquet_file = tmp_path / "test_fix_data.parquet"
        parser = FIXParser()
        df = parser.parse_log_file(log_file)

        assert not df.empty, "Parsed DataFrame should not be empty"
        assert 'MessageType' in df.columns, "DataFrame should have MessageType column"

        parser.save_to_parquet(df, parquet_file)
        assert parquet_file.exists(), "Parquet file should be created"

        # Step 3: Validate data
        report_file = tmp_path / "test_validation_report.txt"
        engine = ValidationEngine(parquet_file)

        try:
            results = engine.validate_all()
            assert len(results) > 0, "Should have validation results"

            engine.generate_report(report_file)
            assert report_file.exists(), "Report file should be created"

            # Check that report contains expected content
            report_content = report_file.read_text()
            assert "FX TRADING DATA VALIDATION REPORT" in report_content
            assert "PASSED" in report_content or "FAILED" in report_content

        finally:
            engine.close()


def test_fix_generator():
    """Test FIX log generator produces valid output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_log.txt"
        generator = FIXLogGenerator(seed=123)
        generator.generate_log_file(num_orders=10, output_path=log_file)

        assert log_file.exists()

        # Check file has content
        lines = log_file.read_text().strip().split('\n')
        assert len(lines) > 0, "Log file should have content"

        # Check lines have expected format (timestamp|FIX message)
        for line in lines[:5]:  # Check first 5 lines
            assert '|' in line, "Each line should contain timestamp and FIX message"
            parts = line.split('|', 1)
            assert len(parts) == 2, "Each line should have timestamp and message"


def test_fix_parser():
    """Test FIX parser converts logs to structured data."""
    # Create a sample FIX log
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "sample_log.txt"

        # Write a sample FIX message
        sample_message = "2024-01-01T10:00:00|8=FIX.4.4|9=100|35=D|49=TRADER_001|56=EXCHANGE|34=1|52=20240101-10:00:00.000|11=ORDER_000001|55=EUR/USD|54=1|38=100000|40=2|44=1.12345|59=0|10=123"
        log_file.write_text(sample_message + '\n')

        parser = FIXParser()
        df = parser.parse_log_file(log_file)

        assert not df.empty, "Should parse at least one message"
        assert 'ClOrdID' in df.columns, "Should have ClOrdID column"
        assert 'Symbol' in df.columns, "Should have Symbol column"
        assert 'OrderQty' in df.columns, "Should have OrderQty column"


def test_validation_engine():
    """Test validation engine runs queries."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create minimal Parquet file for testing
        import pandas as pd

        # Create sample data
        data = {
            'MessageType': ['NewOrderSingle', 'NewOrderSingle'],
            'ClOrdID': ['ORDER_001', 'ORDER_002'],
            'Symbol': ['EUR/USD', 'GBP/USD'],
            'Side': ['1', '2'],
            'OrderQty': [100000, 200000],
            'OrdType': ['1', '2'],
            'Price': [None, 1.2345],
            'Timestamp': ['2024-01-01T10:00:00', '2024-01-01T10:01:00'],
        }
        df = pd.DataFrame(data)

        parquet_file = Path(tmpdir) / "test_data.parquet"
        df.to_parquet(parquet_file, index=False)

        engine = ValidationEngine(parquet_file)

        try:
            # Run a simple validation
            result = engine.run_validation(
                "Test Validation",
                "SELECT COUNT(*) FROM fix_data WHERE OrderQty IS NULL"
            )

            assert result is not None
            assert 'status' in result
            assert result['status'] in ['PASS', 'FAIL', 'ERROR']

        finally:
            engine.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

