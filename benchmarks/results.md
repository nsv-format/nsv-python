# Load test results

Python 3.13, 4 cores of a Xeon at 2.1 GHz, 15 GB of memory. Medians of 9 runs. What was timed, and on which files, is in the [README](README.md).

### Read `flights`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.load(f)`, pure Python | 1.39 | 1.33–2.02 | 466 |
| `nsv.load(f)`, Rust | 1.05 | 0.96–1.11 | 916 |
| `list(csv.reader(f))` | 0.84 | 0.80–0.97 | 372 |
| `json.load(f)` | 0.63 | 0.57–0.66 | 424 |
| `for row in nsv.Reader(f): pass` | 1.24 | 1.21–1.33 | 0 |
| `for row in csv.reader(f): pass` | 0.45 | 0.44–0.78 | 0 |

### Write `flights`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.dump(rows, f)` | 0.68 | 0.65–1.17 | 0 |
| `f.write(nsv.dumps(rows))`, pure Python | 0.77 | 0.72–0.81 | 85 |
| `f.write(nsv.dumps(rows))`, Rust | 0.87 | 0.82–0.89 | 400 |
| `csv.writer(f).writerows(rows)` | 0.57 | 0.55–0.63 | 0 |
| `f.write(json.dumps(rows))` | 0.40 | 0.38–0.41 | 102 |

### Read `dictionary`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.load(f)`, pure Python | 0.27 | 0.25–0.40 | 95 |
| `nsv.load(f)`, Rust | 0.25 | 0.23–0.27 | 173 |
| `list(csv.reader(f))` | 0.18 | 0.18–0.22 | 72 |
| `json.load(f)` | 0.15 | 0.14–0.23 | 87 |
| `for row in nsv.Reader(f): pass` | 0.30 | 0.28–0.32 | 0 |
| `for row in csv.reader(f): pass` | 0.10 | 0.09–0.16 | 0 |

### Write `dictionary`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.dump(rows, f)` | 0.21 | 0.20–0.22 | 0 |
| `f.write(nsv.dumps(rows))`, pure Python | 0.16 | 0.15–0.18 | 18 |
| `f.write(nsv.dumps(rows))`, Rust | 0.21 | 0.20–0.24 | 75 |
| `csv.writer(f).writerows(rows)` | 0.10 | 0.10–0.11 | 0 |
| `f.write(json.dumps(rows))` | 0.10 | 0.10–0.18 | 23 |

### Read `source_code`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.load(f)`, pure Python | 1.13 | 1.11–1.32 | 139 |
| `nsv.load(f)`, Rust | 0.19 | 0.18–0.22 | 156 |
| `list(csv.reader(f))` | 0.20 | 0.20–0.30 | 26 |
| `json.load(f)` | 0.21 | 0.19–0.30 | 119 |
| `for row in nsv.Reader(f): pass` | 1.02 | 1.00–1.43 | 8 |
| `for row in csv.reader(f): pass` | 0.20 | 0.19–0.28 | 3 |

### Write `source_code`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.dump(rows, f)` | 0.06 | 0.05–0.07 | 4 |
| `f.write(nsv.dumps(rows))`, pure Python | 0.14 | 0.13–0.17 | 116 |
| `f.write(nsv.dumps(rows))`, Rust | 0.18 | 0.17–0.20 | 129 |
| `csv.writer(f).writerows(rows)` | 0.35 | 0.34–0.37 | 4 |
| `f.write(json.dumps(rows))` | 0.19 | 0.18–0.28 | 119 |

### Read `champernowne`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.load(f)`, pure Python | 16.75 | 16.32–20.42 | 2,438 |
| `nsv.load(f)`, Rust | 4.37 | 4.20–4.60 | 3,484 |
| `list(csv.reader(f))` | 8.06 | 7.73–9.25 | 1,551 |
| `json.load(f)` | 3.47 | 3.27–3.92 | 1,722 |
| `for row in nsv.Reader(f): pass` | 9.55 | 9.10–9.73 | 0 |
| `for row in csv.reader(f): pass` | 2.76 | 2.55–2.89 | 0 |

### Write `champernowne`

| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |
|---|---:|---:|---:|
| `nsv.dump(rows, f)` | 5.26 | 5.16–5.96 | 0 |
| `f.write(nsv.dumps(rows))`, pure Python | 4.21 | 4.17–4.51 | 888 |
| `f.write(nsv.dumps(rows))`, Rust | 4.58 | 4.47–4.70 | 1,522 |
| `csv.writer(f).writerows(rows)` | 2.19 | 2.16–2.31 | 0 |
| `f.write(json.dumps(rows))` | 2.12 | 2.06–3.11 | 343 |

### Read `flights`, from 1/16 of the file to 8 times the file

| Seconds | 1/16 | 1/4 | 1 | 4 | 8 |
|---|---:|---:|---:|---:|---:|
| `nsv.load(f)`, pure Python | 0.07 | 0.31 | 1.39 | 7.33 | 17.15 |
| `nsv.load(f)`, Rust | 0.06 | 0.26 | 1.05 | 4.23 | 8.25 |
| `list(csv.reader(f))` | 0.05 | 0.18 | 0.84 | 4.21 | 9.71 |
| `json.load(f)` | 0.04 | 0.15 | 0.63 | 2.28 | 4.66 |
| `for row in nsv.Reader(f): pass` | 0.08 | 0.32 | 1.24 | 4.90 | 9.88 |
| `for row in csv.reader(f): pass` | 0.03 | 0.11 | 0.45 | 1.82 | 3.61 |

| Peak memory, MB | 1/16 | 1/4 | 1 | 4 | 8 |
|---|---:|---:|---:|---:|---:|
| `nsv.load(f)`, pure Python | 29 | 124 | 466 | 1,829 | 3,659 |
| `nsv.load(f)`, Rust | 56 | 230 | 916 | 3,447 | 7,096 |
| `list(csv.reader(f))` | 23 | 94 | 372 | 1,488 | 2,976 |
| `json.load(f)` | 26 | 107 | 424 | 1,692 | 3,384 |
| `for row in nsv.Reader(f): pass` | 0 | 0 | 0 | 0 | 0 |
| `for row in csv.reader(f): pass` | 0 | 0 | 0 | 0 | 0 |

