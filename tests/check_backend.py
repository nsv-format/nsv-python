"""Fail unless nsv uses the given backend, pure or rust."""
import sys
from types import FunctionType

import nsv

print(nsv.__file__, nsv.loads, nsv.dumps)
for f in (nsv.loads, nsv.dumps):
    actual = 'pure' if isinstance(f, FunctionType) else 'rust'
    if actual != sys.argv[1]:
        sys.exit(f'expected {sys.argv[1]}, got {actual}: {f}')
