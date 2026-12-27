"""Time one implementation on one input, in a process of its own. Used by run.py."""
import gc
import json
import sys
import time
from statistics import median

from implementations import ARMS

SAMPLE_NS = 25_000_000
SAMPLES = 5


def size_of(argument):
    if isinstance(argument, list):
        return sum(sys.getsizeof(cell) for row in argument for cell in row)
    return sys.getsizeof(argument)


def main():
    operation, arm, path = sys.argv[1:]
    prepare, function = ARMS[operation][arm]
    with open(path, encoding='utf-8', newline='') as f:
        argument = prepare(f.read())
    size = size_of(argument)

    def sample(loops):
        gc.collect()
        cpu, wall = time.process_time_ns(), time.perf_counter_ns()
        for _ in range(loops):
            function(argument)
        wall, cpu = time.perf_counter_ns() - wall, time.process_time_ns() - cpu
        return wall / loops, cpu / loops

    first, _ = sample(1)
    loops = 1
    while True:
        estimate, _ = sample(loops)
        if estimate * loops >= SAMPLE_NS / 2:
            break
        loops *= 2
    loops = max(1, round(SAMPLE_NS / estimate))
    samples = [sample(loops) for _ in range(SAMPLES)]

    # str can keep a UTF-8 copy of itself, all calls after the first would then be cheaper than in real use
    assert size_of(argument) == size, 'the argument was modified'
    print(json.dumps({
        'first': first, 'loops': loops, 'wall': median(w for w, _ in samples), 'cpu': median(c for _, c in samples),
    }))


if __name__ == '__main__':
    main()
