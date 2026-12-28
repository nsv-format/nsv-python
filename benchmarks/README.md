# Load tests

How long it takes, and how much memory, to read a whole file into a list of rows, or to write one. Not meant to be merged.

[Results](results.md)

## Files

The same rows are stored as NSV, CSV and JSON (a list of lists of strings).

| Name | Contents | Rows | Cells | NSV size |
|---|---|---:|---:|---:|
| `flights` | Every flight out of New York in 2013, from the `nycflights13` package | 336,777 | 6,398,763 | 31 MB |
| `dictionary` | Chinese words with their frequency and part of speech, from the `jieba` package | 349,046 | 1,047,138 | 5 MB |
| `source_code` | Every `.py` file of pandas 3.0.5, as its path and its text | 1,423 | 2,846 | 22 MB |
| `champernowne` | The stress test from `nsv-tests`, with half of the cells in need of escaping | 10,761,682 | 21,523,361 | 92 MB |

First cells of a row from each:

- `flights`: `2013`, `1`, `1`, `517`, `515`, `2`, `830`, `819`, `11`, `UA`
- `dictionary`: `天全县`, `5`, `nr`
- `source_code`: `pandas-3.0.5/generate_pxi.py`, `import argparse⏎import os⏎⏎from Cython import Tempita⏎…`

`flights` is also read cut down to 1/16 and 1/4, and repeated 4 and 8 times.

## What is timed

The code in the first column of each table, along with opening and closing the file, as in

```python
with open('flights.nsv', encoding='utf-8', newline='') as f:
    rows = nsv.load(f)
```

- "Rust" is `nsv` from a wheel, "pure Python" is the same without its extension.
- Every run is a new process that does this once. Imports are done before the clock starts, and freeing the result is not included.
- Files are read once beforehand, so this does not measure the disk. When writing, the rows are already in memory, and the file is closed but not synced.
- Peak memory is on top of what the process used before the start, so for writing it excludes the rows.
- The order of the runs is random.
- `load_test.py --check` compares every result to the original rows, and every written file to the original file. It passed before the measurements.

## Running

```sh
python -m venv venv
benchmarks/build.sh venv/bin/python
venv/bin/python benchmarks/data.py data path/to/nsv-tests
venv/bin/python benchmarks/load_test.py results.jsonl --data data > results.md  # 45 minutes, needs 8 GB of memory
```

[micro](micro) has benchmarks of single functions on small generated inputs.
