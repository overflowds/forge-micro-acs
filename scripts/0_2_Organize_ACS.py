# -*- coding: utf-8 -*-
"""
Created on Wed Aug  5 10:05:49 2026

@author: sawye312
"""

"""Clean ACS categorical variables using the shared multi-survey spec."""

from pathlib import Path

import pandas as pd


current_directory = Path.cwd()
input_dir = current_directory.parent.parent / "1_fetch/data"
output_dir = current_directory.parent / "data"
spec_dir = Path(__file__).resolve().parents[1] / "specs"

vintage = 2024
record_type = "PERSON"
vintage_short = str(vintage)[-4:]

input_file = input_dir / f"FETCH_ACS_1YR_{vintage}_US_{record_type}.parquet"
output_file = output_dir / f"ORGANIZE_ACS_1YR_{vintage}_US_{record_type}.parquet"



spec_file_all = spec_dir / "Multi-survey spec categorical.xlsx"
spec_file_ACS = spec_dir / "ACS spec categorical.xlsx"

def clean_code(value):
    """Make values such as 1, 1.0, and '1' match."""
    if pd.isna(value):
        return "<BLANK>"

    value = str(value).strip()
    number = pd.to_numeric(value, errors="coerce")

    if pd.notna(number) and float(number).is_integer():
        return str(int(number))

    return value


# Read the shared spec, then keep only ACS for the selected vintage.
spec_multi = pd.read_excel(spec_file_all, dtype=object)
spec_ACS = pd.read_excel(spec_file_ACS, dtype=object)
spec = pd.concat([spec_multi, spec_ACS ], ignore_index=True)
spec.columns = spec.columns.str.strip().str.lower()

spec = spec[
    spec["data_source"].astype(str).str.strip().str.upper().eq("ACS")
    & pd.to_numeric(spec["vintage"], errors="coerce").eq(vintage)
    & spec["record_type"].str.strip().str.upper().isin([record_type, "BOTH"])
].copy()

if spec.empty:
    raise ValueError(
        f"No ACS specification rows were found for vintage {vintage}."
    )
print(f"{record_type}: {spec['recode_variable'].nunique()} recodes selected")
# Read the ACS public-use file.
df = pd.read_parquet(input_file)
source_df = df.copy(deep=False)

# Each row in the spec maps one ACS source value to one recode value.
for recode_variable, recode_spec in spec.groupby(
    "recode_variable",
    sort=False,
):
    source_variables = (
        recode_spec["source_variable"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
    )

    if len(source_variables) != 1:
        raise ValueError(
            f"{recode_variable} has more than one ACS source variable: "
            f"{list(source_variables)}"
        )

    source_variable = source_variables[0]

    if source_variable not in df.columns:
        raise KeyError(
            f"Source variable '{source_variable}' for "
            f"'{recode_variable}' was not found in the ACS file."
        )

    source_values = source_df[source_variable].map(clean_code)

    value_mapping = dict(
        zip(
            recode_spec["source_value"].map(clean_code),
            recode_spec["recode_value"],
        )
    )

    label_mapping = dict(
        zip(
            recode_spec["source_value"].map(clean_code),
            recode_spec["recode_label"],
        )
    )

    df[recode_variable] = source_values.map(value_mapping)
    df[f"{recode_variable}_Label"] = source_values.map(label_mapping)
    
    

output_dir.mkdir(parents=True, exist_ok=True)
df.to_parquet(output_file, index=False, compression="zstd")
print(f"Created {output_file}")
