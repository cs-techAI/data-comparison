from __future__ import annotations

import io
import zipfile
from typing import List

import pandas as pd
import streamlit as st

from src.comparator import compare_csvs, result_to_csv_dict


st.set_page_config(page_title="CSV Input vs Output Comparator", layout="wide")

st.title("CSV Comparator (Input vs Output)")
st.caption(
    "Upload two CSVs (Input + Output), choose key column(s), and generate mismatch + schema change reports."
)

col1, col2 = st.columns(2)
with col1:
    input_file = st.file_uploader("Upload INPUT CSV", type=["csv"], key="input_csv")
with col2:
    output_file = st.file_uploader("Upload OUTPUT CSV", type=["csv"], key="output_csv")

def read_csv(file) -> pd.DataFrame:
    # robust reading; you can tweak encoding if needed
    return pd.read_csv(file)

if input_file and output_file:
    try:
        input_df = read_csv(input_file)
        output_df = read_csv(output_file)
    except Exception as e:
        st.error(f"Failed to read CSVs: {e}")
        st.stop()

    st.subheader("Preview")
    p1, p2 = st.columns(2)
    with p1:
        st.write("INPUT (top 20 rows)")
        st.dataframe(input_df.head(20), use_container_width=True)
    with p2:
        st.write("OUTPUT (top 20 rows)")
        st.dataframe(output_df.head(20), use_container_width=True)

    # choose keys from intersection
    common_cols = sorted(list(set(input_df.columns).intersection(set(output_df.columns))))
    if not common_cols:
        st.error("No common columns between the two files. Cannot align rows.")
        st.stop()

    st.subheader("Comparison Settings")
    st.write("Pick one or more **key columns** to align rows (example: Employee Number).")
    default_key = [common_cols[0]]  # safe default
    key_cols: List[str] = st.multiselect(
        "Key column(s)",
        options=common_cols,
        default=default_key,
        help="These columns must uniquely identify rows (or at least mostly).",
    )

    run = st.button("Run Comparison ✅", type="primary")

    if run:
        try:
            res = compare_csvs(input_df=input_df, output_df=output_df, key_cols=key_cols)
        except Exception as e:
            st.error(str(e))
            st.stop()

        st.success("Comparison complete!")

        st.subheader("Summary")
        st.dataframe(res.summary, use_container_width=True)

        a, b = st.columns(2)
        with a:
            st.subheader("New columns in OUTPUT")
            st.dataframe(res.new_columns_in_output.head(50), use_container_width=True)
        with b:
            st.subheader("Missing columns in OUTPUT")
            st.dataframe(res.missing_columns_in_output, use_container_width=True)

        c, d = st.columns(2)
        with c:
            st.subheader("Rows missing in OUTPUT (present in INPUT)")
            st.dataframe(res.missing_rows_in_output.head(50), use_container_width=True)
        with d:
            st.subheader("Extra rows in OUTPUT (not in INPUT)")
            st.dataframe(res.extra_rows_in_output.head(50), use_container_width=True)

        st.subheader("Mismatched cells (shared columns)")
        st.dataframe(res.mismatched_cells.head(200), use_container_width=True)

        # Prepare downloads
        csv_map = result_to_csv_dict(res)

        # Build a ZIP containing all CSVs
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, data in csv_map.items():
                zf.writestr(fname, data)
        zip_buffer.seek(0)

        st.download_button(
            label="Download all reports as ZIP",
            data=zip_buffer,
            file_name="csv_comparison_reports.zip",
            mime="application/zip",
        )

        st.write("Or download individual files:")
        dl1, dl2, dl3 = st.columns(3)
        items = list(csv_map.items())

        # show up to 6 buttons nicely
        cols = [dl1, dl2, dl3]
        for i, (fname, data) in enumerate(items):
            with cols[i % 3]:
                st.download_button(
                    label=f"Download {fname}",
                    data=data,
                    file_name=fname,
                    mime="text/csv",
                )
else:
    st.info("Upload both CSV files to begin.")
