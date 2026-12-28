"""Deterministic inputs, as NSV text of roughly the requested size in UTF-8 bytes."""
import random
import string

from nsv.writer import Writer

KIB = 1024
MIB = 1024 * KIB


def _word(r, low=3, high=10, alphabet=string.ascii_lowercase):
    return ''.join(r.choices(alphabet, k=r.randint(low, high)))


def _prose(r, words, alphabet=string.ascii_lowercase):
    return ' '.join(_word(r, alphabet=alphabet) for _ in range(words))


def plain(r, i):
    return [_word(r, 4, 14, string.ascii_letters + string.digits) for _ in range(10)]


def numbers(r, i):
    return [str(i)] + [str(r.randint(0, 10 ** 6)) for _ in range(4)] + [repr(r.gauss(0, 100)) for _ in range(5)]


def realistic(r, i):
    first, last = _word(r).title(), _word(r).title()
    return [
        f'{i:06d}', f'{first} {last}', f'{first}.{last}@{_word(r)}.com'.lower(),
        f'20{r.randint(10, 26)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}', f'{r.uniform(0, 10 ** 4):.2f}',
        r.choice(['Active', 'Inactive']), f'{_prose(r, 4)}\n{_prose(r, 6)}' if r.random() < 0.2 else '',
    ]


def newlines(r, i):
    return [f'{_word(r)}\n{_word(r)}\n{_word(r)}' if r.random() < 1 / 3 else _word(r) for _ in range(10)]


def backslashes(r, i):
    return [r.choice([
        f'C:\\{_word(r)}\\{_word(r)}\\{_word(r)}.txt', f'\\\\{_word(r)}\\share\\{_word(r)}',
        f'{_word(r)}: \\d+\\.\\d+\\.\\d+', f'\\textbf{{{_word(r)}}} \\textit{{{_word(r)}}}',
    ]) for _ in range(10)]


def mixed(r, i):
    return [r.choice([
        _prose(r, 2), f'{_word(r)}\n{_word(r)}', f'{_word(r)}\\{_word(r)}', '',
        f'{_word(r)}, {_word(r)}, {_word(r)}', f'{_word(r)} "{_word(r)}"',
    ]) for _ in range(10)]


def wide(r, i):
    return [_word(r, 4, 14) for _ in range(1000)]


def narrow(r, i):
    return [_word(r, 4, 14)]


def long_cells(r, i):
    return [_prose(r, 700) + '\n' + _prose(r, 100) for _ in range(4)]


def ragged(r, i):
    return [_word(r) if r.random() < 0.7 else '' for _ in range(r.choice([0, 0, 1, 3, 8, 20]))]


def cyrillic(r, i):
    return [_word(r, 4, 14, 'абвгдежзийклмнопрстуфхцчшщъыьэюя') for _ in range(10)]


def emoji(r, i):
    return [_word(r) + r.choice('🦆🎉🚀🌍') if r.random() < 0.3 else _word(r) for _ in range(10)]


CORPORA = [
    plain, numbers, realistic, newlines, backslashes, mixed, wide, narrow, long_cells, ragged, cyrillic, emoji,
]
SIZES = [KIB, 4 * KIB, 16 * KIB, 60 * KIB, 68 * KIB, 256 * KIB, MIB, 4 * MIB, 16 * MIB]


def generate(corpus, size):
    r = random.Random(f'{corpus.__name__} {size}')
    parts, total, i = [], 0, 0
    while total < size:
        row = ''.join(Writer.escape(cell) + '\n' for cell in corpus(r, i)) + '\n'
        parts.append(row)
        total += len(row.encode())
        i += 1
    if len(parts) > 1 and total > size:
        parts.pop()
    return ''.join(parts)


def inputs():
    """Yield (name, size, corpus): every corpus at 1 MiB, and plain at every size."""
    for corpus in CORPORA:
        yield corpus.__name__, MIB, corpus
    for size in SIZES:
        if size != MIB:
            yield plain.__name__, size, plain
