#!/bin/sh
# Install nsv as shipped, that is a release build and not an editable install, and build the candidates.
# Usage: benchmarks/build.sh path/to/venv/bin/python
set -eu
python=$(realpath "$1" -s)
cd "$(dirname "$0")/.."
"$python" -m pip install setuptools setuptools-rust wheel
NSV_BUILD_RUST=1 "$python" setup.py bdist_wheel -d benchmarks/dist
"$python" -m pip install --force-reinstall benchmarks/dist/*.whl
cd benchmarks/micro/rust
PYO3_PYTHON=$python cargo build --release --locked
cp target/release/lib_candidates.so ../_candidates.abi3.so
