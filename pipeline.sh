#!/bin/bash
#
# FX E2E Automation Pipeline Runner
#
# Read me like you're 15:
# This file is a step-by-step recipe (a "pipeline") that tells your
# computer to:
#   1) make some fake trading messages (called FIX logs),
#   2) turn those logs into a table file (Parquet), and
#   3) check the data with some rules (validations) and write a report.
# You can change how many messages to create, where to save files, etc.
# The script prints friendly messages so you know what's happening.
#
# What is FIX? It's a text format used in finance to send trading orders.
# What is Parquet? It's a fast, compact file format for tables of data.
# What is DuckDB? It's a simple database we use to run checks with SQL.
#
# The lines that start with # are comments — they explain what the code does.
#
# This script runs the complete FX trading validation pipeline:
# 1. Generate synthetic FIX logs
# 2. Parse logs into Parquet format
# 3. Run DuckDB validations
# 4. Generate reports
#

set -e  # If any command fails, stop the script immediately (so we don't continue after errors)

# Colors for output
# These weird-looking codes make the terminal text colored.
# We use them to show warnings (yellow), success (green), and errors (red).
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default parameters
# Think of these like "settings" with default values.
# You can override any of them by setting an environment variable before running, e.g.:
#   NUM_ORDERS=200 ./pipeline.sh
# The syntax VAR=${VAR:-default} means: if VAR is empty, use "default".
NUM_ORDERS=${NUM_ORDERS:-100}        # how many orders to generate
SEED=${SEED:-42}                     # random seed so results are repeatable
LOG_FILE=${LOG_FILE:-fix_logs.txt}   # where to save the generated FIX log
PARQUET_FILE=${PARQUET_FILE:-fix_data.parquet}   # where to save the parsed data
REPORT_FILE=${REPORT_FILE:-validation_report.txt} # where to save the validation report

# Parse command line arguments
# This lets you change settings using flags like --num-orders 200
# Example usage:
#   ./pipeline.sh --num-orders 200 --seed 7 --output-dir ./out
while [[ $# -gt 0 ]]; do
    case $1 in
        -n|--num-orders)
            NUM_ORDERS="$2"
            shift 2
            ;;
        -s|--seed)
            SEED="$2"
            shift 2
            ;;
        -o|--output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  -n, --num-orders NUM    Number of orders to generate (default: 100)"
            echo "  -s, --seed SEED         Random seed for reproducibility (default: 42)"
            echo "  -o, --output-dir DIR    Output directory for all files (default: current dir)"
            echo "  --help                  Show this help message"
            echo ""
            echo "Environment variables:"
            echo "  NUM_ORDERS              Number of orders (overridden by -n)"
            echo "  SEED                    Random seed (overridden by -s)"
            echo "  LOG_FILE                FIX log file name (default: fix_logs.txt)"
            echo "  PARQUET_FILE            Parquet file name (default: fix_data.parquet)"
            echo "  REPORT_FILE             Report file name (default: validation_report.txt)"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Set output directory
# If you pass --output-dir, we make that folder and put all outputs inside it.
if [ -n "$OUTPUT_DIR" ]; then
    mkdir -p "$OUTPUT_DIR"
    LOG_FILE="$OUTPUT_DIR/$LOG_FILE"
    PARQUET_FILE="$OUTPUT_DIR/$PARQUET_FILE"
    REPORT_FILE="$OUTPUT_DIR/$REPORT_FILE"
fi

echo "=========================================="
echo "FX E2E Automation Pipeline"
echo "=========================================="
echo ""
echo "Parameters:"
echo "  Number of orders: $NUM_ORDERS"
echo "  Random seed: $SEED"
echo "  Log file: $LOG_FILE"
echo "  Parquet file: $PARQUET_FILE"
echo "  Report file: $REPORT_FILE"
echo ""

# Step 1: Generate FIX logs
# We call a Python script that writes a text file full of fake FIX messages.
echo -e "${YELLOW}[1/3]${NC} Generating synthetic FIX logs..."
python3 fix_generator.py --num-orders "$NUM_ORDERS" --seed "$SEED" --output "$LOG_FILE"

# After running, we verify the file exists. If it doesn't, we stop with an error.
if [ ! -f "$LOG_FILE" ]; then
    echo -e "${RED}ERROR:${NC} Failed to generate FIX logs"
    exit 1
fi

echo -e "${GREEN}✓${NC} Generated FIX logs: $LOG_FILE"
echo ""

# Step 2: Parse logs to Parquet
# We take the FIX text file and convert it into a Parquet table for fast processing.
echo -e "${YELLOW}[2/3]${NC} Parsing FIX logs to Parquet format..."
python3 fix_parser.py "$LOG_FILE" --output "$PARQUET_FILE"

# Again, check that the Parquet file was really created.
if [ ! -f "$PARQUET_FILE" ]; then
    echo -e "${RED}ERROR:${NC} Failed to parse FIX logs"
    exit 1
fi

echo -e "${GREEN}✓${NC} Parsed to Parquet: $PARQUET_FILE"
echo ""

# Step 3: Run validations
# Now we run SQL rules on the Parquet data using DuckDB to catch problems.
echo -e "${YELLOW}[3/3]${NC} Running DuckDB validations..."
python3 validation.py "$PARQUET_FILE" --output "$REPORT_FILE"

# Finally, check that a human-readable report file was created.
if [ ! -f "$REPORT_FILE" ]; then
    echo -e "${RED}ERROR:${NC} Failed to generate validation report"
    exit 1
fi

echo -e "${GREEN}✓${NC} Validation report: $REPORT_FILE"
echo ""

# Summary
# At the end, we print where all the files were saved so you can find them.
echo "=========================================="
echo "Pipeline Complete!"
echo "=========================================="
echo ""
echo "Output files:"
echo "  • FIX logs: $LOG_FILE"
echo "  • Parquet data: $PARQUET_FILE"
echo "  • Validation report: $REPORT_FILE"
echo "  • JSON report: ${REPORT_FILE%.txt}.json"
echo ""

# Check if pytest is available and run tests if requested
# If you have pytest installed, we offer to run an extra integration test.
# Press y to run it, or anything else to skip. This is optional.
if command -v pytest &> /dev/null; then
    read -p "Run integration tests? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "Running integration tests..."
        pytest test_e2e.py -v
    fi
fi

echo ""
echo "Done!"

