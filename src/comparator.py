from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Tuple

import pandas as pd

from .utils import normalize_df, safe_str


@dataclass
class CompareResult:
    summary: pd.DataFrame
    new_columns_in_output: pd.DataFrame
    missing_columns_in_output: pd.DataFrame
    missing_rows_in_output: pd.DataFrame
    extra_rows_in_output: pd.DataFrame
    mismatched_cells: pd.DataFrame


def compare_csvs(
    input_df: pd.DataFrame,
    output_df: pd.DataFrame,
    key_cols: List[str],
) -> CompareResult:
    """
    Compares input vs output using key columns.
    Produces:
      - new columns in output
      - missing columns in output
      - missing/extra rows by key
      - mismatched cell-level differences for common columns (excluding keys)
    """
    if not key_cols:
        raise ValueError("Please provide at least one key column to align rows (e.g., employee_number).")

    # Normalize both
    input_df = normalize_df(input_df)
    output_df = normalize_df(output_df)

    # Validate keys exist
    for k in key_cols:
        if k not in input_df.columns:
            raise ValueError(f"Key column '{k}' not found in INPUT CSV.")
        if k not in output_df.columns:
            raise ValueError(f"Key column '{k}' not found in OUTPUT CSV.")

    input_cols = set(input_df.columns)
    output_cols = set(output_df.columns)

    common_cols = sorted(list(input_cols.intersection(output_cols)))
    new_cols_in_output = sorted(list(output_cols - input_cols))
    missing_cols_in_output = sorted(list(input_cols - output_cols))

    # Build key strings (supports multi-key)
    def build_key(df: pd.DataFrame) -> pd.Series:
        return df[key_cols].astype("string").fillna("").agg("||".join, axis=1)

    input_df = input_df.copy()
    output_df = output_df.copy()
    input_df["_key"] = build_key(input_df)
    output_df["_key"] = build_key(output_df)

    # If keys are duplicated, comparisons become ambiguous. We'll still proceed but report counts.
    input_key_dupes = int(input_df["_key"].duplicated().sum())
    output_key_dupes = int(output_df["_key"].duplicated().sum())

    # Index by key for alignment
    input_idxed = input_df.set_index("_key", drop=True)
    output_idxed = output_df.set_index("_key", drop=True)

    input_keys = set(input_idxed.index)
    output_keys = set(output_idxed.index)

    missing_rows_keys = sorted(list(input_keys - output_keys))
    extra_rows_keys = sorted(list(output_keys - input_keys))
    common_keys = sorted(list(input_keys.intersection(output_keys)))

    missing_rows_in_output = input_idxed.loc[missing_rows_keys].reset_index(names="_key") if missing_rows_keys else pd.DataFrame(columns=["_key"])
    extra_rows_in_output = output_idxed.loc[extra_rows_keys].reset_index(names="_key") if extra_rows_keys else pd.DataFrame(columns=["_key"])

    # New columns report: include key + new columns (from output) for all rows
    if new_cols_in_output:
        new_columns_in_output = output_idxed.reset_index(names="_key")[["_key"] + new_cols_in_output]
    else:
        new_columns_in_output = pd.DataFrame(columns=["_key"])

    # Missing columns report: list them as rows for clarity
    missing_columns_in_output = pd.DataFrame({"missing_in_output": missing_cols_in_output})

    # Mismatch report for common columns excluding key columns
    compare_cols = [c for c in common_cols if c not in key_cols]

    mismatches = []
    if common_keys and compare_cols:
        # Slice aligned frames
        in_aligned = input_idxed.loc[common_keys, compare_cols]
        out_aligned = output_idxed.loc[common_keys, compare_cols]

        # Cell-by-cell comparison
        for col in compare_cols:
            s_in = in_aligned[col].map(safe_str)
            s_out = out_aligned[col].map(safe_str)

            diff_mask = s_in.ne(s_out)
            if diff_mask.any():
                diff_keys = s_in.index[diff_mask].tolist()
                for k in diff_keys:
                    mismatches.append(
                        {
                            "_key": k,
                            "column": col,
                            "input_value": s_in.loc[k],
                            "output_value": s_out.loc[k],
                        }
                    )

    mismatched_cells = pd.DataFrame(mismatches, columns=["_key", "column", "input_value", "output_value"])

    # Build a summary
    summary = pd.DataFrame(
        [
            {"metric": "input_rows", "value": len(input_df)},
            {"metric": "output_rows", "value": len(output_df)},
            {"metric": "common_columns_count", "value": len(common_cols)},
            {"metric": "new_columns_in_output_count", "value": len(new_cols_in_output)},
            {"metric": "missing_columns_in_output_count", "value": len(missing_cols_in_output)},
            {"metric": "missing_rows_in_output_count", "value": len(missing_rows_keys)},
            {"metric": "extra_rows_in_output_count", "value": len(extra_rows_keys)},
            {"metric": "mismatched_cells_count", "value": len(mismatched_cells)},
            {"metric": "input_key_duplicates_count", "value": input_key_dupes},
            {"metric": "output_key_duplicates_count", "value": output_key_dupes},
        ]
    )

    return CompareResult(
        summary=summary,
        new_columns_in_output=new_columns_in_output,
        missing_columns_in_output=missing_columns_in_output,
        missing_rows_in_output=missing_rows_in_output,
        extra_rows_in_output=extra_rows_in_output,
        mismatched_cells=mismatched_cells,
    )


def result_to_csv_dict(res: CompareResult) -> Dict[str, bytes]:
    """
    Convert result tables into a dict of {filename: csv_bytes}
    """
    def to_bytes(df: pd.DataFrame) -> bytes:
        return df.to_csv(index=False).encode("utf-8")

    return {
        "summary.csv": to_bytes(res.summary),
        "new_columns_in_output.csv": to_bytes(res.new_columns_in_output),
        "missing_columns_in_output.csv": to_bytes(res.missing_columns_in_output),
        "missing_rows_in_output.csv": to_bytes(res.missing_rows_in_output),
        "extra_rows_in_output.csv": to_bytes(res.extra_rows_in_output),
        "mismatched_cells.csv": to_bytes(res.mismatched_cells),
    }
