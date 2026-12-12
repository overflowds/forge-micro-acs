# -*- coding: utf-8 -*-
"""
Created on Wed Aug  5 10:05:49 2026

@author: chasesaw
"""

"""Clean ACS categorical variables using the shared multi-survey spec."""

from pathlib import Path

import pandas as pd


repo_root = Path(__file__).resolve().parents[1]
data_dir = repo_root / "data"
spec_dir = repo_root / "specs"

vintage = 2024

spec_file_all = spec_dir / "Multi-survey spec categorical.csv"
spec_file_ACS = spec_dir / "ACS spec categorical.csv"


def clean_code(value):
    """Make values such as 1, 1.0, and '1' match."""
    if pd.isna(value):
        return "<BLANK>"

    value = str(value).strip()
    number = pd.to_numeric(value, errors="coerce")

    if pd.notna(number) and float(number).is_integer():
        return str(int(number))

    return value


def organize_record_type(record_type, record_spec):
    input_file = data_dir / f"FETCH_ACS_1YR_{vintage}_US_{record_type}.parquet"
    output_file = data_dir / f"ORGANIZE_ACS_1YR_{vintage}_US_{record_type}.parquet"

    if record_spec.empty:
        raise ValueError(
            f"No ACS specification rows were found for {record_type} records in {vintage}."
        )
    print(f"{record_type}: {record_spec['recode_variable'].nunique()} recodes selected")
    # Read the ACS public-use file.
    df = pd.read_parquet(input_file)
    source_df = df.copy(deep=False)

    # Each row in the spec maps one ACS source value to one recode value.
    for recode_variable, recode_spec in record_spec.groupby(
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

    df.to_parquet(output_file, index=False, compression="zstd")
    print(f"Created {output_file}")


# Read the shared spec, then keep only ACS for the selected vintage.
spec_multi = pd.read_csv(spec_file_all, dtype=object, encoding="utf-8-sig")
spec_ACS = pd.read_csv(spec_file_ACS, dtype=object, encoding="utf-8-sig")
spec = pd.concat([spec_multi, spec_ACS], ignore_index=True)
spec.columns = spec.columns.str.strip().str.lower()

spec = spec[
    spec["data_source"].astype(str).str.strip().str.upper().eq("ACS")
    & pd.to_numeric(spec["vintage"], errors="coerce").eq(vintage)
].copy()

# Preserve numeric category codes when reading the text-based specifications.
spec["recode_value"] = pd.to_numeric(spec["recode_value"], errors="raise")
spec_record_types = spec["record_type"].str.strip().str.upper()
data_dir.mkdir(parents=True, exist_ok=True)

for record_type in ("PERSON", "HOUSING"):
    record_spec = spec.loc[spec_record_types.isin([record_type, "BOTH"])]
    organize_record_type(record_type, record_spec)
