"""Check that everything we time gives the right answer. Nothing should be measured before this passes."""
import io
import itertools
import random

import nsv

from corpora import KIB, generate, inputs
from implementations import ARMS, candidates, csv_loads, pure, pure_dumps_bytes, pure_loads_bytes, read_all, rust

STR_LOADS = {'rust': rust.loads, 'rebuilt': candidates.loads, 'borrowing': candidates.loads_borrowing}
STR_DUMPS = {'rust': rust.dumps, 'rebuilt': candidates.dumps, 'nsv.Writer': ARMS['dumps']['Writer'][1]}
BYTES_LOADS = {'pure': pure_loads_bytes, 'rust': candidates.loads_bytes}
BYTES_DUMPS = {'pure': pure_dumps_bytes, 'rust': candidates.dumps_bytes}


def same(expected, implementations, argument):
    for name, function in implementations.items():
        actual = function(argument)
        assert actual == expected, f'{name} differs on {argument[:80]!r}'


def check(s):
    rows = pure.loads(s)
    text = pure.dumps(rows)
    byte_rows = [[cell.encode() for cell in row] for row in rows]
    same(rows, STR_LOADS, s)
    same(text, STR_DUMPS, rows)
    same(byte_rows, BYTES_LOADS, s.encode())
    same(text.encode(), BYTES_DUMPS, byte_rows)
    assert pure.loads(text) == rows

    # Reader keeps an incomplete last row to itself, loads returns it
    complete = s in ('', '\n') or s.endswith('\n\n')
    assert read_all(s) == (rows if complete else rows[:-1]), repr(s)


def check_bytes(b):
    rows = pure_loads_bytes(b)
    assert [[cell.decode('latin-1') for cell in row] for row in rows] == pure.loads(b.decode('latin-1'))
    same(rows, BYTES_LOADS, b)
    same(pure_dumps_bytes(rows), BYTES_DUMPS, rows)
    assert pure_loads_bytes(pure_dumps_bytes(rows)) == rows


def main():
    assert type(rust.loads) is type(candidates.loads) and pure.loads.__module__ == 'nsv._pure_core'
    count = 0
    for length in range(9):
        for chars in itertools.product('an\\\n\r', repeat=length):
            check(''.join(chars))
            count += 1
    r = random.Random(0)
    alphabet = ['a', 'n', '\\', '\n', '\n', '\r', '\0', 'é', 'ж', '\u2028', '\ufeff', '🦆']
    for _ in range(3000):
        check(''.join(r.choices(alphabet, k=r.randint(0, 300))))
        check_bytes(bytes(r.choices([*range(256)] + [10, 92] * 60, k=r.randint(0, 300))))
        count += 2
    # Rust goes parallel from 64 KiB, so chunk boundaries have to land in all sorts of places
    for size in range(63 * KIB, 67 * KIB, 97):
        check(''.join(r.choices(alphabet, k=size)))
        count += 1
    for name, size, corpus in inputs():
        s = generate(corpus, size)
        check(s)
        rows = pure.loads(s)
        assert csv_loads(ARMS['dumps']['csv'][1](rows)) == rows
        count += 1

    stream = io.StringIO()
    reader, writer = nsv.Reader(stream), nsv.Writer(stream)
    for part, expected in [('a\nb', []), ('c\n', []), ('\n', [['a', 'bc']]), ('\n', [[]])]:
        position = stream.tell()
        stream.write(part)
        stream.seek(position)
        assert list(reader) == expected
    before = stream.getvalue()
    writer.write_row(['x', ''])
    assert stream.getvalue() == before + 'x\n\\\n\n'
    print(f'{count} inputs, all implementations agree')


if __name__ == '__main__':
    main()
