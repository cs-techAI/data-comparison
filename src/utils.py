from __future__ import annotations

import pandas as pd


def normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize values to reduce false mismatches:
    - trim strings
    - treat empty strings as NA
    - keep original dtypes where possible, but comparisons will be string-safe later.
    """
    out = df.copy()

    # Strip whitespace for object/string columns
    for col in out.columns:
        if pd.api.types.is_object_dtype(out[col]) or pd.api.types.is_string_dtype(out[col]):
            out[col] = out[col].astype("string").str.strip()

    # Convert empty strings to NA (common in CSVs)
    out = out.replace({"": pd.NA, " ": pd.NA})

    return out


def safe_str(x) -> str:
    """
    Consistent comparison representation.
    - NA/NaN -> ""
    - Everything else -> string
    """
    if pd.isna(x):
        return ""
    return str(x)
