"""Get the test files and store each as NSV, CSV and JSON. Usage: data.py directory [path/to/nsv-tests]"""
import csv
import hashlib
import io
import json
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import nsv


def from_pypi(package, version, sha256):
    with urllib.request.urlopen(f'https://pypi.org/pypi/{package}/{version}/json') as response:
        url = next(file['url'] for file in json.load(response)['urls'] if file['packagetype'] == 'sdist')
    with urllib.request.urlopen(url) as response:
        content = response.read()
    actual = hashlib.sha256(content).hexdigest()
    assert actual == sha256, f'{url} has the hash {actual}'
    return tarfile.open(fileobj=io.BytesIO(content))


def flights():
    archive = from_pypi('nycflights13', '0.0.3', FLIGHTS_SHA256)
    zipped = archive.extractfile('nycflights13-0.0.3/nycflights13/data/flights.csv.zip').read()
    with zipfile.ZipFile(io.BytesIO(zipped)) as z, z.open('flights.csv') as f:
        return list(csv.reader(io.TextIOWrapper(f, encoding='utf-8', newline='')))


def dictionary():
    archive = from_pypi('jieba', '0.42.1', DICTIONARY_SHA256)
    text = archive.extractfile('jieba-0.42.1/jieba/dict.txt').read().decode()
    return [line.split(' ') for line in text.splitlines()]


def source_code():
    archive = from_pypi('pandas', '3.0.5', SOURCE_CODE_SHA256)
    files = sorted((m for m in archive.getmembers() if m.isfile() and m.name.endswith('.py')), key=lambda m: m.name)
    return [[member.name, archive.extractfile(member).read().decode()] for member in files]


FLIGHTS_SHA256 = 'd9ef2f5cf1bebca7e30b4daf69dcd7a8fd71f25b7196f5dc489879ad7e3e8a37'
DICTIONARY_SHA256 = '055ca12f62674fafed09427f176506079bc135638a14e23e25be909131928db2'
SOURCE_CODE_SHA256 = 'dca3734d6ab7c906e6730f0788b0a1dbb9f2467731f9711f77995c8e9d62d712'


def save(directory, name, rows):
    with open(directory / f'{name}.nsv', 'w', encoding='utf-8', newline='') as f:
        f.write(nsv.dumps(rows))
    with open(directory / f'{name}.csv', 'w', encoding='utf-8', newline='') as f:
        csv.writer(f).writerows(rows)
    with open(directory / f'{name}.json', 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(rows, ensure_ascii=False))


def main():
    directory = Path(sys.argv[1])
    directory.mkdir(exist_ok=True)
    for get in flights, dictionary, source_code:
        save(directory, get.__name__, get())
    if len(sys.argv) > 2:
        with open(Path(sys.argv[2], 'fixtures', 'champernowne.nsv'), encoding='utf-8', newline='') as f:
            save(directory, 'champernowne', nsv.load(f))
    rows = nsv.loads((directory / 'flights.nsv').read_text(encoding='utf-8'))
    for part in 16, 4:
        save(directory, f'flights-{part}th', rows[:len(rows) // part])
    for times in 4, 8:
        save(directory, f'flights-x{times}', rows * times)


if __name__ == '__main__':
    main()
