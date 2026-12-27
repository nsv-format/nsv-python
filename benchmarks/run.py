"""Run the benchmarks and write raw measurements to a .jsonl file. See README.md for the method."""
import argparse
import json
import os
import platform
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from corpora import MIB, generate, inputs
from implementations import ARMS, ENVIRONMENT, nsv, rust

HERE = Path(__file__).parent


def output(*command):
    try:
        return subprocess.run(command, stdout=subprocess.PIPE, cwd=HERE, check=True).stdout.decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def cpu_ticks():
    """(stolen by the hypervisor, total)"""
    try:
        ticks = [int(n) for n in Path('/proc/stat').read_text().split('\n')[0].split()[1:9]]
    except OSError:
        return 0, 1
    return ticks[7], sum(ticks)


def environment():
    cpu = [line.split(':')[1].strip() for line in output('cat', '/proc/cpuinfo').split('\n') if 'model name' in line]
    return {
        'python': sys.version, 'platform': platform.platform(), 'cpu': cpu[0] if cpu else platform.processor(),
        'cores': os.cpu_count(), 'rustc': output('rustc', '--version'), 'nsv': nsv.__version__,
        'commit': output('git', 'describe', '--always', '--dirty', '--exclude=*'), 'extension': rust.__file__,
        'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('results', type=Path)
    parser.add_argument('--blocks', type=int, default=15)
    parser.add_argument('--inputs', nargs='*', help='corpora to use, at 1 MiB only. All of them at all sizes by default')
    parser.add_argument('--operations', nargs='*', default=list(ARMS), choices=list(ARMS))
    args = parser.parse_args()

    r = random.Random(0)
    with tempfile.TemporaryDirectory() as directory, open(args.results, 'x') as results:
        print(json.dumps({**environment(), 'blocks': args.blocks}), file=results)
        groups = []
        for name, size, corpus in inputs():
            if args.inputs and (name not in args.inputs or size != MIB):
                continue
            path = Path(directory, f'{name}-{size}.nsv')
            path.write_bytes(generate(corpus, size).encode())
            groups += [(operation, name, size, path) for operation in args.operations]

        for block in range(args.blocks):
            r.shuffle(groups)
            started = time.time()
            for operation, name, size, path in groups:
                arms = list(ARMS[operation])
                r.shuffle(arms)
                for arm in arms:
                    steal, total = cpu_ticks()
                    done = subprocess.run(
                        [sys.executable, str(HERE / 'measure.py'), operation, arm, str(path)],
                        stdout=subprocess.PIPE, check=True, env={**os.environ, **ENVIRONMENT.get(arm, {})},
                    )
                    steal, total = (after - before for after, before in zip(cpu_ticks(), (steal, total)))
                    print(json.dumps({
                        'block': block, 'operation': operation, 'input': name, 'size': size, 'arm': arm,
                        **json.loads(done.stdout), 'steal': round(steal / max(total, 1), 4),
                    }), file=results, flush=True)
            print(f'block {block + 1}/{args.blocks}: {time.time() - started:.0f} s', file=sys.stderr, flush=True)


if __name__ == '__main__':
    main()
