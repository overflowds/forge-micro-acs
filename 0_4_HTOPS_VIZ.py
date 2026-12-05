# -*- coding: utf-8 -*-
"""
Created on Wed Aug  5 15:19:24 2026

@author: sawye312
"""


from pathlib import Path
import pandas as pd


current_directory = Path.cwd()
input_dir = current_directory.parent.parent / "3_refine/data"
output_dir = current_directory.parent / "data"
ds_dir = current_directory.parent.parent / "1_fetch/spec"

source_list = pd.read_excel(ds_dir/"FORGE Mini Data Source List.xlsx")

htops_source = source_list[source_list['data_source']=='HTOPS']

vintage_list = htops_source['vintage'].tolist()

for vintage in vintage_list:
    vintage_short = str(vintage)[-4:]
    
    input_file = input_dir /  f"REFINE_HTOPS_{vintage}.csv"
    output_file = output_dir / f"Visualization_HTOPS_{vintage}.csv"
    
    
    # Read the HTOPS organize file.
    df = pd.read_csv(input_file, dtype=object)
    
    req_vars = ['SCRAMID',"PWEIGHT",'HWEIGHT']
    
    label_vars = [col for col in df.columns if "_Label" in col]
    
    all_vars = req_vars+label_vars
    
    df_skinny = df[all_vars]
    
    out = df_skinny.rename(columns=lambda col: col.removesuffix("_Label"))
    
    output_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_file, index=False)
    
    print(f"Created {output_file}")