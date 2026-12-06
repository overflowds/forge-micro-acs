# -*- coding: utf-8 -*-
"""
Created on Wed Aug  5 11:59:34 2026

@author: sawye312
"""

from pathlib import Path
import pandas as pd
import numpy as np


current_directory = Path.cwd()
input_dir = current_directory.parent.parent / "2_organize/data"
output_dir = current_directory.parent / "data"

vintage = 2024
vintage_short = str(vintage)[-4:]

input_file = input_dir /  f"ORGANIZE_ACS_{vintage}.csv"
output_file = output_dir / f"REFINE_ACS_{vintage}.csv"



# Read the HTOPS organize file.
df = pd.read_csv(input_file, dtype=object)
df_head = df.head()

#These are the advanced hard coded recodes needed for certain topics in the ACS File.


#AGE BINS

df["AGEP"] = pd.to_numeric(df["AGEP"], errors="coerce")

conditions = [
         (df["AGEP"].astype(int) < 30),
         (df["AGEP"].astype(int) <40 ),
         (df["AGEP"].astype(int) < 50),
         (df["AGEP"].astype(int) < 60),
         (df["AGEP"].astype(int) < 70),
         (df["AGEP"].astype(int) < 80),
         (df["AGEP"].astype(int) >= 80)]
values = [1,2,3,4,5,6,7]

df['HTOPS_AGE'] = np.select(conditions, values, default=-998)

conditions = [
         (df["AGEP"].astype(int) < 30),
         (df["AGEP"].astype(int) <40 ),
         (df["AGEP"].astype(int) < 50),
         (df["AGEP"].astype(int) < 60),
         (df["AGEP"].astype(int) < 70),
         (df["AGEP"].astype(int) < 80),
         (df["AGEP"].astype(int) >= 80)]
values = ['Under 30','30 to 39','40 to 49','50 to 59','60 to 69','70 to 79','80 and over']

df['HTOPS_AGE_Label'] = np.select(conditions, values, default="ERROR")

output_dir.mkdir(parents=True, exist_ok=True)
df.to_csv(output_file, index=False)

print(f"Created {output_file}")