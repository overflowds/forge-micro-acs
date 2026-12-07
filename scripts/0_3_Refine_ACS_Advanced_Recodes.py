# -*- coding: utf-8 -*-
"""
Created on Wed Aug  5 11:59:34 2026

@author: sawye312
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd


repo_root = Path(__file__).resolve().parents[1]
data_dir = repo_root / "data"
vintage = 2024
input_file = data_dir / f"ORGANIZE_ACS_1YR_{vintage}_US_PERSON.parquet"
output_file = data_dir / f"REFINE_ACS_1YR_{vintage}_US_PERSON.parquet"

df = pd.read_parquet(input_file)

# AGEP is reported in whole years, from 0 through 99 in the 2024 ACS.
age = pd.to_numeric(df["AGEP"], errors="coerce")
whole_years = age.where(age.eq(age.round()))
age_group = pd.cut(
    whole_years,
    bins=[0, 18, 30, 40, 50, 60, 70, 80, 100],
    right=False,
    labels=False,
)
df["HTOPS_AGE"] = age_group.fillna(-998).astype("int64")
df["HTOPS_AGE_Label"] = df["HTOPS_AGE"].map({
    0: "Under 18",
    1: "18 to 29",
    2: "30 to 39",
    3: "40 to 49",
    4: "50 to 59",
    5: "60 to 69",
    6: "70 to 79",
    7: "80 and over",
    -998: "ERROR",
})

with TemporaryDirectory(dir=data_dir) as temp_dir:
    temp_file = Path(temp_dir) / output_file.name
    df.to_parquet(temp_file, index=False, compression="zstd")
    temp_file.replace(output_file)

print(f"Created {output_file}")
