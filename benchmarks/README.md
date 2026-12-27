# Benchmarks

Compares the pure Python codec, the Rust extension as shipped, a few candidates for it, and `csv`. Not meant to be merged.

## Results

1 MiB inputs, Python 3.13, 4 cores of a Xeon at 2.1 GHz. How many times faster than pure Python, with a 95% confidence interval. All tables are in [results](results), with raw data.

| Content | Rust `loads` | Rust `loads`, borrowing | Rust `loads_bytes` | Rust `dumps` |
|---|---:|---:|---:|---:|
| plain | 0.98 (0.93–1.00) | 1.27 (1.22–1.35) | 2.21 (2.14–2.26) | 0.92 (0.89–0.94) |
| numbers | 0.97 (0.87–1.01) | 1.29 (1.25–1.37) | 2.00 (1.92–2.06) | 0.85 (0.83–0.93) |
| realistic | 1.64 (1.57–1.76) | 2.08 (1.99–2.30) | 3.51 (3.40–3.71) | 0.98 (0.95–1.01) |
| newlines | 3.38 (3.29–3.54) | 3.90 (3.63–4.01) | 6.15 (5.97–6.35) | 1.18 (1.14–1.21) |
| backslashes | 9.31 (8.38–9.75) | 8.97 (8.40–9.84) | 13.72 (12.53–14.01) | 1.28 (1.21–1.31) |
| mixed | 2.74 (2.70–2.87) | 2.88 (2.76–3.03) | 4.74 (4.54–4.93) | 1.11 (1.10–1.13) |
| wide | 1.26 (1.19–1.28) | 1.71 (1.59–1.75) | 2.83 (2.61–2.97) | 1.00 (1.00–1.02) |
| narrow | 0.90 (0.87–0.94) | 1.16 (1.12–1.25) | 1.59 (1.53–1.78) | 0.68 (0.67–0.70) |
| long_cells | 24.87 (22.30–27.46) | 24.67 (22.73–26.00) | 59.87 (51.22–62.38) | 0.50 (0.49–0.51) |
| ragged | 1.14 (1.10–1.17) | 1.42 (1.39–1.47) | 2.15 (1.96–2.30) | 0.97 (0.95–1.00) |
| cyrillic | 0.64 (0.59–0.65) | 0.77 (0.73–0.80) | 2.55 (2.42–2.58) | 0.55 (0.53–0.55) |
| emoji | 0.87 (0.84–0.91) | 1.13 (1.10–1.22) | 2.69 (2.49–2.79) | 0.83 (0.81–0.85) |

`loads_bytes` is compared to decoding and then `loads`, and returns `bytes` cells. It and borrowing are candidates, neither is in the extension.

- **Rust `loads` pays off when cells contain newlines or backslashes**, at 1.6 to 25 times. On the other inputs it is between 0.6 and 1.3 times as fast as pure Python.
- **Text outside of ASCII makes Rust slower than pure Python**, both in `loads` and in `dumps`. Cyrillic is the worst case, at 0.64 and 0.55.
- **Rust `dumps` is not faster overall**, 0.5 to 1.3 times. For plain text, converting the arguments to Rust strings alone takes about 80% of the time that pure Python needs for everything.
- **Borrowing cells instead of allocating a `String` for each** makes Rust `loads` 1.2 to 1.4 times as fast wherever unescaping does not dominate, with no measurable slowdown elsewhere.
- **Size matters little.** On plain text, Rust `loads` goes from 1.5 times as fast at 1 KiB to 1.0 at 60 KiB and 1.1 at 16 MiB. Going parallel, from 64 KiB, does not help at 68 KiB yet.
- **Threads give Rust `loads` at most 1.5 times** over a single one, at the cost of more CPU time in total.
- **`csv` reads plain text as fast as pure `loads`**, and is slower than pure `dumps` at writing in all cases but one, where they are equal.
- **On Python 3.8, Rust compares better**: 1.35 for `loads` and 1.5 for `dumps` on plain text. 3.14 is close to 3.13.

## Method

- `verify.py` first checks that all implementations agree: on every string of up to 8 characters out of `an\`, LF and CR, on random text and bytes, on sizes around the 64 KiB at which Rust goes parallel, and on every input that gets timed.
- The extension comes from a wheel, built in release mode and installed. Candidates are a separate crate with the same dependencies, so the shipped code stays as it is.
- Every measurement is a new process. It calibrates the number of calls to take about 25 ms, takes 5 such samples, and reports the median. Garbage collection stays on, as it would be in use. Freeing the result is a part of the call.
- Everything compared to each other on an input runs back to back, in random order. This is a block, and there are 15 of them, spread over the whole run. Speedups are calculated within a block, so slow drift of the machine cancels out.
- The tables show the median over blocks. Confidence intervals come from order statistics, without assuming a distribution.
- Inputs are random rather than a repeated pattern, and of the same size in bytes, so that contents can be compared.

Controls:

- `pure, again` is the same function as `pure`. All 20 inputs come out within 4% of each other.
- `rust, rebuilt` is the shipped source compiled as a part of the candidates. It is within 5%, except for `dumps` of `ragged`, at 10%. So a difference below 10% between two builds may be due to nothing but code layout.

Limits: one machine, virtual, and one CPU architecture. No memory measurements. The intervals are for one comparison at a time, with hundreds of comparisons a few will miss.

## Running

```sh
python -m venv venv
benchmarks/build.sh venv/bin/python
venv/bin/python benchmarks/verify.py
venv/bin/python benchmarks/run.py results.jsonl     # about 55 minutes, leave the machine alone
venv/bin/python benchmarks/report.py results.jsonl  # or: report.py results.jsonl rust
```
