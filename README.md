# CSV Comparator (Input vs Output)

This app compares two CSV files:
- INPUT = original/raw data
- OUTPUT = processed/transformed data you want to validate

## What it checks
1. Schema differences
   - New columns in OUTPUT (present in output, not in input)
   - Missing columns in OUTPUT (present in input, not in output)

2. Row-level differences (aligned using KEY columns)
   - Missing rows in OUTPUT (keys exist in input but not in output)
   - Extra rows in OUTPUT (keys exist in output but not in input)

3. Cell-level mismatches
   - For all COMMON columns (excluding key columns), it checks value equality.
   - Produces a `mismatched_cells.csv` report with key + column + input_value + output_value.

## Reports generated
- summary.csv
- new_columns_in_output.csv
- missing_columns_in_output.csv
- missing_rows_in_output.csv
- extra_rows_in_output.csv
- mismatched_cells.csv

## How it works (high-level)
1. Read both CSVs into pandas dataframes
2. Normalize text fields (trim spaces, treat empty as NA)
3. Identify common columns + schema diffs
4. Build a composite key from selected key columns
5. Align rows by key and compare shared columns
6. Generate separate result tables and allow downloads

## Run locally

### 1) Create venv (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

### 2) Install deps
pip install -r requirements.txt

### 3) Run Streamlit
streamlit run app.py
