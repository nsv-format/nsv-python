"""Everything that gets compared: ARMS[operation][name] = (prepare the argument from NSV text, function)."""
import csv
import importlib.util
import io
import sys

import nsv
import nsv.core
from nsv import _rust as rust

import _candidates as candidates


def _pure_core():
    """nsv.core once more, with the Rust extension hidden from it."""
    spec = importlib.util.spec_from_file_location('nsv._pure_core', nsv.core.__file__)
    module = importlib.util.module_from_spec(spec)
    sys.modules['nsv._rust'] = None
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules['nsv._rust'] = rust
    return module


pure = _pure_core()


def pure_loads_bytes(b):
    data = []
    row = []
    lines = b.split(b'\n')
    if lines[-1] == b'':
        lines.pop()
    for line in lines:
        if line == b'':
            data.append(row)
            row = []
        elif b'\\' in line:
            row.append(nsv.Reader.unescape(line.decode('latin-1')).encode('latin-1'))
        else:
            row.append(line)
    if row:
        data.append(row)
    return data


def pure_dumps_bytes(data):
    lines = []
    for row in data:
        for cell in row:
            if cell == b'':
                cell = b'\\'
            elif b'\n' in cell or b'\\' in cell:
                cell = cell.replace(b'\\', b'\\\\').replace(b'\n', b'\\n')
            lines.append(cell)
        lines.append(b'')
    lines.append(b'')
    return b'\n'.join(lines)


def read_all(s):
    return list(nsv.Reader(io.StringIO(s)))


def write_all(rows):
    out = io.StringIO()
    nsv.Writer(out).write_rows(rows)
    return out.getvalue()


def csv_loads(s):
    return list(csv.reader(io.StringIO(s, newline='')))


def csv_dumps(rows):
    out = io.StringIO(newline='')
    csv.writer(out).writerows(rows)
    return out.getvalue()


def _text(s):
    return s


def _bytes(s):
    return s.encode()


def _csv(s):
    return csv_dumps(pure.loads(s))


def _byte_rows(s):
    return pure_loads_bytes(s.encode())


ARMS = {
    'loads': {
        'pure': (_text, pure.loads),
        'pure, again': (_text, pure.loads),
        'rust': (_text, rust.loads),
        'rust, 1 thread': (_text, rust.loads),
        'rust, rebuilt': (_text, candidates.loads),
        'rust, borrowing': (_text, candidates.loads_borrowing),
        'rust, no Python objects': (_text, candidates.decode_only),
        'Reader': (_text, read_all),
        'csv': (_csv, csv_loads),
    },
    'loads from bytes': {
        'pure': (_bytes, lambda b: pure.loads(b.decode())),
        'rust': (_bytes, lambda b: rust.loads(b.decode())),
        'rust, borrowing': (_bytes, lambda b: candidates.loads_borrowing(b.decode())),
        'pure loads_bytes': (_bytes, pure_loads_bytes),
        'rust loads_bytes': (_bytes, candidates.loads_bytes),
    },
    'dumps': {
        'pure': (pure.loads, pure.dumps),
        'pure, again': (pure.loads, pure.dumps),
        'rust': (pure.loads, rust.dumps),
        'rust, rebuilt': (pure.loads, candidates.dumps),
        'rust, conversion only': (pure.loads, candidates.extract_only),
        'Writer': (pure.loads, write_all),
        'csv': (pure.loads, csv_dumps),
    },
    'dumps to bytes': {
        'pure': (pure.loads, lambda rows: pure.dumps(rows).encode()),
        'rust': (pure.loads, lambda rows: rust.dumps(rows).encode()),
        'pure dumps_bytes': (_byte_rows, pure_dumps_bytes),
        'rust dumps_bytes': (_byte_rows, candidates.dumps_bytes),
    },
}
ENVIRONMENT = {'rust, 1 thread': {'RAYON_NUM_THREADS': '1'}}
