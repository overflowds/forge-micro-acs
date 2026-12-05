"""
Downloads ACS microdata from Census Bureau website. Based on Excel document <FORGE Mini Data Source List.xlsx> 
Exports each vintage as one parquet file. 

Originally Created on Wed Aug  5 09:25:08 2026
Last Major Update  on Fri Nov 20 12:04:00 2026
@author: Robert Chase Sawyer
"""

#Import Packages
from __future__ import annotations
import io
import zipfile
import requests
from pathlib import Path
import pandas as pd

from fnmatch import fnmatchcase

from tempfile import TemporaryDirectory
import pyarrow as pa
import pyarrow.parquet as pq

# Directory Paths
current_directory = Path.cwd()
input_dir = current_directory.parent / 'spec'
output_dir = current_directory.parent / 'data'
output_dir.mkdir(parents=True, exist_ok=True)

data_source = 'ACS'

#Grab the source list, filter for HTOPS, put the different vintages in a list. 
source_list = pd.read_excel(input_dir/"FORGE Mini Data Source List.xlsx")
df_data_source = source_list.loc[
    (source_list["data_source"] == data_source) &
    (source_list["access_type"] == "FTP")
].copy()

for source_row in df_data_source.itertuples(index=False):
    
    response = requests.get(source_row.url, timeout=120)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
        members = sorted(
            name for name in zip_file.namelist()
            if fnmatchcase(name, source_row.filename)
        )
        
        if len(members) != 2:
            raise ValueError(
                f"Expected 2 CSV parts for {source_row.filename!r} "
                f"in {source_row.url}, found {members}"
                )
        output_path = output_dir / source_row.output_filename

        with zip_file.open(members[0]) as source_file:
            columns = pd.read_csv(source_file, nrows=0).columns

        schema = pa.schema([(col, pa.string()) for col in columns])
        rows_read = 0

        with TemporaryDirectory(dir=output_dir) as temp_dir:
            temp_path = Path(temp_dir) / output_path.name

            with pq.ParquetWriter(temp_path, schema, compression="zstd") as writer:
                for member in members:
                    member_rows = 0

                    with zip_file.open(member) as source_file:
                        for chunk in pd.read_csv(
                            source_file,
                            dtype="string[pyarrow]",
                            chunksize=15_000,
                            keep_default_na=False,
                            na_values=[""],
                        ):
                            if not chunk.columns.equals(columns):
                                raise ValueError(f"Columns differ in {member}")

                            table = pa.Table.from_pandas(chunk, schema=schema, preserve_index=False)
                            writer.write_table(table)
                            member_rows += len(chunk)

                    print(f"{member}: {member_rows:,} rows")
                    rows_read += member_rows

            rows_written = pq.read_metadata(temp_path).num_rows
            if rows_written != rows_read:
                raise ValueError(f"Read {rows_read:,} rows but wrote {rows_written:,}")

            temp_path.replace(output_path)

        print(f"{output_path.name}: {rows_written:,} rows")
