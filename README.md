# FX E2E Python Automation Project

This project simulates a mini FX trading validation platform built using **Python**, **pandas**, **polars**, and **DuckDB**. It parses simulated FIX logs, validates data consistency, and generates reports automatically.

## Features

- ✅ Generate synthetic FIX order logs
- ✅ Parse and load logs into structured Parquet tables
- ✅ Run DuckDB SQL validations and produce PASS/FAIL reports
- ✅ Full end-to-end pytest integration test
- ✅ Bash pipeline runner for automation

## Project Structure

```
fx_e2e_automation/
├── requirements.txt          # Python dependencies
├── fix_generator.py          # Synthetic FIX log generator
├── fix_parser.py             # FIX log parser (FIX → Parquet)
├── validation.py             # DuckDB validation engine
├── test_e2e.py               # End-to-end integration tests
├── pipeline.sh               # Bash pipeline runner
└── README.md                 # This file
```

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd fx_e2e_automation
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Make pipeline script executable:**
   ```bash
   chmod +x pipeline.sh
   ```

## Usage

### Quick Start: Run the Complete Pipeline

Run the entire pipeline with default settings:

```bash
./pipeline.sh
```

Or with custom parameters:

```bash
./pipeline.sh --num-orders 200 --seed 123 --output-dir ./output
```

### Manual Execution

You can also run each step individually:

#### 1. Generate FIX Logs

```bash
python3 fix_generator.py --num-orders 100 --seed 42 --output fix_logs.txt
```

Options:
- `--num-orders, -n`: Number of orders to generate (default: 100)
- `--seed, -s`: Random seed for reproducibility (default: 42)
- `--output, -o`: Output file path (default: fix_logs.txt)

#### 2. Parse FIX Logs to Parquet

```bash
python3 fix_parser.py fix_logs.txt --output fix_data.parquet
```

Options:
- `input_log`: Input FIX log file path (required)
- `--output, -o`: Output Parquet file path (default: fix_data.parquet)

#### 3. Run Validations

```bash
python3 validation.py fix_data.parquet --output validation_report.txt
```

Options:
- `parquet_file`: Input Parquet file path (required)
- `--output, -o`: Output report file path (default: validation_report.txt)

### Run Integration Tests

```bash
pytest test_e2e.py -v
```

## Validation Rules

The validation engine checks the following:

1. **Required Fields Present** - All new orders must have ClOrdID, Symbol, Side, OrderQty
2. **No Duplicate ClOrdIDs** - Each new order must have a unique ClOrdID
3. **Positive Order Quantities** - Order quantities must be positive
4. **Limit Orders Have Price** - Limit orders (OrdType=2) must have a price
5. **Cancel/Replace References Valid Order** - Cancel/Replace requests must reference existing orders
6. **Execution Report Quantities Valid** - Execution reports must have valid cumulative quantities
7. **All Messages Have Timestamp** - All messages must have a timestamp
8. **Valid Symbol Format** - Symbols must be in XXX/YYY format
9. **Valid Side Values** - Side must be 1 (Buy) or 2 (Sell)
10. **Message Sequence Consistency** - Message sequence numbers should be unique per sender

## FIX Message Types Supported

- **NewOrderSingle (D)** - New order requests
- **OrderCancelRequest (F)** - Order cancellation requests
- **OrderCancelReplaceRequest (G)** - Order modification requests
- **ExecutionReport (8)** - Order execution reports

## Output Files

After running the pipeline, you'll get:

- **`fix_logs.txt`** - Generated FIX log file
- **`fix_data.parquet`** - Parsed structured data in Parquet format
- **`validation_report.txt`** - Human-readable validation report
- **`validation_report.json`** - Machine-readable JSON validation report

## Example Report

```
================================================================================
FX TRADING DATA VALIDATION REPORT
================================================================================
Generated: 2024-01-01T10:00:00
Data Source: fix_data.parquet

Summary: 8/10 PASSED, 2 FAILED, 0 ERROR(S)

--------------------------------------------------------------------------------

1. ✓ Required Fields Present: PASS
2. ✓ No Duplicate ClOrdIDs: PASS
3. ✗ Positive Order Quantities: FAIL
   Issues Found: 2
   Details: [('ORDER_0045', -100)]
...
```

## Environment Variables

You can customize the pipeline using environment variables:

```bash
export NUM_ORDERS=200
export SEED=123
export LOG_FILE=my_logs.txt
export PARQUET_FILE=my_data.parquet
export REPORT_FILE=my_report.txt

./pipeline.sh
```

## Dependencies

- **pandas** (>=2.0.0) - Data manipulation and Parquet I/O
- **polars** (>=0.19.0) - Fast DataFrame operations
- **duckdb** (>=0.9.0) - In-process SQL analytics
- **pytest** (>=7.4.0) - Testing framework
- **pyarrow** (>=13.0.0) - Parquet file format support

## Development

### Running Tests

```bash
# Run all tests
pytest test_e2e.py -v

# Run specific test
pytest test_e2e.py::test_e2e_pipeline -v
```

### Code Structure

- **`fix_generator.py`** - `FIXLogGenerator` class for generating synthetic FIX messages
- **`fix_parser.py`** - `FIXParser` class for parsing FIX logs to pandas/polars DataFrames
- **`validation.py`** - `ValidationEngine` class for running DuckDB SQL validations
- **`test_e2e.py`** - Pytest test suite for end-to-end validation

## License

This is a demonstration project for educational purposes.

## Contributing

Feel free to extend this project with additional validations, message types, or features!

