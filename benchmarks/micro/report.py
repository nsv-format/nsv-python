"""Turn raw measurements into Markdown tables. Usage: report.py results.jsonl [baseline]"""
import json
import sys
from collections import defaultdict
from math import comb
from statistics import median

BASELINE = sys.argv[2] if len(sys.argv) > 2 else 'pure'


def interval(values):
    """A confidence interval of at least 95% for the median, from order statistics. Assumes no distribution."""
    values = sorted(values)
    n, k, tail = len(values), 0, 0.0
    while k < n // 2 and tail + comb(n, k) / 2 ** n <= 0.025:
        tail += comb(n, k) / 2 ** n
        k += 1
    k = max(k, 1)
    return values[k - 1], values[n - k]


def size_name(size):
    return f'{size >> 20} MiB' if size >= 1 << 20 else f'{size >> 10} KiB'


def ratio(baseline, values):
    """How many times faster than the baseline, comparing only within the same block."""
    ratios = [baseline[block] / values[block] for block in baseline]
    low, high = interval(ratios)
    return f'{median(ratios):.2f} ({low:.2f}–{high:.2f})'


def table(header, rows):
    print('| ' + ' | '.join(header) + ' |')
    print('|---' + '|---:' * (len(header) - 1) + '|')
    for row in rows:
        print('| ' + ' | '.join(row) + ' |')
    print()


def main():
    with open(sys.argv[1]) as f:
        environment, *measurements = map(json.loads, f)
    if environment['blocks'] < 6:
        sys.exit('No 95% confidence interval exists for fewer than 6 blocks')
    times = defaultdict(lambda: defaultdict(dict))
    for m in measurements:
        for metric in ('wall', 'cpu', 'first'):
            times[m['operation'], metric][m['input'], m['size']].setdefault(m['arm'], {})[m['block']] = m[metric]

    for key, value in environment.items():
        print(f'- {key}: {value}')
    steal = [m['steal'] for m in measurements]
    print(f'- time stolen by the hypervisor: {sum(steal) / len(steal):.2%} on average, {max(steal):.1%} at worst\n')
    print(f'Speedups are relative to `{BASELINE}`, higher is faster, with at least 95% confidence intervals.\n')

    for operation in dict.fromkeys(m['operation'] for m in measurements if m['arm'] == BASELINE):
        wall = times[operation, 'wall']
        arms = list(dict.fromkeys(sorted(
            (m['arm'] for m in measurements if m['operation'] == operation), key=lambda arm: (arm != BASELINE, arm),
        )))
        corpora = sorted(key for key in wall if key[1] == 1 << 20)
        sizes = sorted((key for key in wall if key[0] == 'plain'), key=lambda key: key[1])
        for title, keys in ('by content, 1 MiB', corpora), ('by size, plain', sizes if len(sizes) > 1 else []):
            if not keys:
                continue
            print(f'## {operation}, {title}\n')
            label = (lambda key: key[0]) if keys is corpora else (lambda key: size_name(key[1]))
            table(['', f'{BASELINE}, ms', *arms[1:]], [
                [label(key), f'{median(wall[key][BASELINE].values()) / 1e6:.3g}']
                + [ratio(wall[key][BASELINE], wall[key][arm]) for arm in arms[1:]] for key in keys
            ])
        for metric, title in ('first', 'first call in a process'), ('cpu', 'CPU time of all threads'):
            print(f'<details><summary>{operation}, {title}, 1 MiB</summary>\n')
            values = times[operation, metric]
            table(['', f'{BASELINE}, ms', *arms[1:]], [
                [key[0], f'{median(values[key][BASELINE].values()) / 1e6:.3g}']
                + [ratio(values[key][BASELINE], values[key][arm]) for arm in arms[1:]] for key in corpora
            ])
            print('</details>\n')


if __name__ == '__main__':
    main()
