# -*- coding: utf-8 -*-
"""Export labeled 2024 ACS person and housing microdata for visualization.

Created on Wed Aug 5 15:19:24 2026
@author: sawye312
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq


data_dir = Path(__file__).resolve().parents[1] / "data"
vintage = 2024


def write_visualization(input_file, output_file, identifiers, weight):
    source = ds.dataset(input_file, format="parquet")
    label_columns = [name for name in source.schema.names if name.endswith("_Label")]
    if not label_columns:
        raise ValueError(f"No category label columns found in {input_file.name}")

    columns = {name: ds.field(name) for name in identifiers}
    # The fetch stage stores ACS values as text. Weights must be numeric to sum.
    weight_text = pc.utf8_trim_whitespace(ds.field(weight).cast(pa.string()))
    columns[weight] = weight_text.cast(pa.int64())
    for name in label_columns:
        display_name = name.removesuffix("_Label")
        if display_name in columns:
            raise ValueError(
                f"Duplicate visualization column {display_name!r} in {input_file.name}"
            )
        columns[display_name] = ds.field(name)

    scanner = source.scanner(columns=columns)
    output_schema = scanner.projected_schema.remove_metadata()
    with pq.ParquetWriter(output_file, output_schema, compression="zstd") as writer:
        for batch in scanner.to_batches():
            writer.write_batch(batch)


# Only person records have an additional refine stage.
exports = (
    ("PERSON", "REFINE", ("SERIALNO", "SPORDER"), "PWGTP"),
    ("HOUSING", "ORGANIZE", ("SERIALNO",), "WGTP"),
)

with TemporaryDirectory(dir=data_dir) as temp_dir:
    staged_files = []
    for record_type, stage, identifiers, weight in exports:
        suffix = f"ACS_1YR_{vintage}_US_{record_type}.parquet"
        input_file = data_dir / f"{stage}_{suffix}"
        staged_file = Path(temp_dir) / f"Visualization_{suffix}"
        write_visualization(input_file, staged_file, identifiers, weight)
        staged_files.append(staged_file)

    for staged_file in staged_files:
        output_file = data_dir / staged_file.name
        staged_file.replace(output_file)
        print(f"Created {output_file}")
