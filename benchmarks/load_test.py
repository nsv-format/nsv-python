"""Read and write whole files, once per process, recording time and peak memory. See README.md."""
import argparse
import gc
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from itertools import zip_longest
from pathlib import Path
from statistics import median

FILES = ['flights', 'dictionary', 'source_code', 'champernowne']
SCALED = ['flights-16th', 'flights-4th', 'flights', 'flights-x4', 'flights-x8']

# name: (extension of the file, whether nsv has its Rust extension, the code that gets timed)
READ = {
    'nsv.load(f), pure Python': ('nsv', False, lambda f: nsv.load(f)),
    'nsv.load(f), Rust': ('nsv', True, lambda f: nsv.load(f)),
    'list(csv.reader(f))': ('csv', False, lambda f: list(csv.reader(f))),
    'json.load(f)': ('json', False, lambda f: json.load(f)),
    'for row in nsv.Reader(f): pass': ('nsv', False, lambda f: iterate(nsv.Reader(f))),
    'for row in csv.reader(f): pass': ('csv', False, lambda f: iterate(csv.reader(f))),
}
WRITE = {
    'nsv.dump(rows, f)': ('nsv', False, lambda f, rows: nsv.dump(rows, f)),
    'f.write(nsv.dumps(rows)), pure Python': ('nsv', False, lambda f, rows: f.write(nsv.dumps(rows))),
    'f.write(nsv.dumps(rows)), Rust': ('nsv', True, lambda f, rows: f.write(nsv.dumps(rows))),
    'csv.writer(f).writerows(rows)': ('csv', False, lambda f, rows: csv.writer(f).writerows(rows)),
    'f.write(json.dumps(rows))': ('json', False, lambda f, rows: f.write(json.dumps(rows, ensure_ascii=False))),
}


def iterate(rows):
    for _ in rows:
        pass


def open_text(path, mode='r'):
    return open(path, mode, encoding='utf-8', newline='')


def memory(field):
    """Of this process, in bytes. VmRSS is current, VmHWM is peak."""
    status = Path('/proc/self/status').read_text()
    return int(status.split(field + ':')[1].split()[0]) * 1024


def start():
    gc.collect()
    Path('/proc/self/clear_refs').write_text('5')  # resets the peak
    return memory('VmRSS'), time.perf_counter()


def stop(started):
    seconds = time.perf_counter() - started[1]
    return {'seconds': seconds, 'memory': memory('VmHWM') - started[0]}


def measure(operation, name, path, check):
    """Runs in a process of its own."""
    global csv, nsv
    extension, rust, function = (READ if operation == 'read' else WRITE)[name]
    if not rust:
        sys.modules['nsv._rust'] = None  # import nsv then acts as if installed without the extension
    import csv
    import nsv
    assert (type(nsv.loads).__name__ == 'builtin_function_or_method') == rust
    csv.field_size_limit(sys.maxsize)

    if operation == 'read':
        with open(f'{path}.{extension}', 'rb') as f:  # so that it is in the page cache
            while f.read(1 << 20):
                pass
        started = start()
        with open_text(f'{path}.{extension}') as f:
            rows = function(f)
        result = stop(started)
        if check and rows is not None:
            with open_text(f'{path}.nsv') as f:
                assert all(a == b for a, b in zip_longest(nsv.Reader(f), rows)), 'wrong rows'
    else:
        with open_text(f'{path}.nsv') as f:
            rows = list(nsv.Reader(f))
        with tempfile.TemporaryDirectory(dir=os.path.dirname(path)) as directory:
            out = os.path.join(directory, 'out')
            started = start()
            with open_text(out, 'w') as f:
                function(f, rows)
            result = stop(started)
            if check:
                subprocess.run(['cmp', out, f'{path}.{extension}'], check=True)
    print(json.dumps(result), flush=True)
    os._exit(0)  # without freeing millions of objects one by one


def run(directory, results, runs, check):
    jobs = [('read', name, file) for file in dict.fromkeys(FILES + SCALED) for name in READ]
    jobs += [('write', name, file) for file in FILES for name in WRITE]
    r = random.Random(0)
    with open(results, 'x') as out:
        print(json.dumps({'python': sys.version.split()[0], 'runs': runs}), file=out)
        for i in range(runs):
            r.shuffle(jobs)
            started = time.time()
            for operation, name, file in jobs:
                command = [sys.executable, __file__, '--measure', operation, name, str(directory / file)]
                done = subprocess.run(command + ['--check'] * check, stdout=subprocess.PIPE, check=True)
                row = {'run': i, 'operation': operation, 'name': name, 'file': file, **json.loads(done.stdout)}
                print(json.dumps(row), file=out, flush=True)
            print(f'run {i + 1}/{runs}: {time.time() - started:.0f} s', file=sys.stderr, flush=True)


def report(results):
    with open(results) as f:
        environment, *rows = map(json.loads, f)
    values = defaultdict(list)
    for row in rows:
        for key in 'seconds', 'memory':
            values[row['operation'], row['file'], row['name'], key].append(row[key])

    def label(name):
        code, _, variant = name.partition('), ')
        return f'`{code})`, {variant}' if variant else f'`{name}`'

    def mb(*key):
        return f'{median(values[(*key, "memory")]) / 1e6:,.0f}'

    for file in FILES:
        for operation, names in ('read', READ), ('write', WRITE):
            print(f'### {operation.title()} `{file}`\n')
            print('| Timed code | Median, s | Fastest–slowest, s | Peak memory, MB |\n|---|---:|---:|---:|')
            for name in names:
                s = values[operation, file, name, 'seconds']
                print(f'| {label(name)} | {median(s):.2f} | {min(s):.2f}–{max(s):.2f} | {mb(operation, file, name)} |')
            print()
    print('### Read `flights`, from 1/16 of the file to 8 times the file\n')
    for title, cell in [
        ('Seconds', lambda file, name: f'{median(values["read", file, name, "seconds"]):.2f}'),
        ('Peak memory, MB', lambda file, name: mb('read', file, name)),
    ]:
        print(f'| {title} | 1/16 | 1/4 | 1 | 4 | 8 |\n|---|' + '---:|' * len(SCALED))
        for name in READ:
            print(f'| {label(name)} | ' + ' | '.join(cell(file, name) for file in SCALED) + ' |')
        print()


def main():
    if sys.argv[1] == '--measure':
        return measure(*sys.argv[2:5], check='--check' in sys.argv)
    parser = argparse.ArgumentParser()
    parser.add_argument('results')
    parser.add_argument('--data', type=Path, help='made by data.py. Without it, only report the results')
    parser.add_argument('--runs', type=int, default=10)
    parser.add_argument('--check', action='store_true', help='check the outputs, slow')
    args = parser.parse_args()
    if args.data:
        run(args.data, args.results, args.runs, args.check)
    report(args.results)


if __name__ == '__main__':
    main()
