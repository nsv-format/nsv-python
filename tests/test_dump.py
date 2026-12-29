import enum
import os
import unittest
from io import StringIO

import nsv
from test_utils import SAMPLES_DATA, dump_sample, dumps_sample, SAMPLES_DIR


class TestDump(unittest.TestCase):
    def test_dump(self):
        for name in SAMPLES_DATA:
            with self.subTest(name=name):
                actual = dump_sample(name)
                file_path = os.path.join(SAMPLES_DIR, f'{name}.nsv')
                with open(file_path, 'r') as f:
                    expected = f.read()
                self.assertEqual(expected, actual)

    def test_dumps(self):
        for name in SAMPLES_DATA:
            with self.subTest(name=name):
                actual = dumps_sample(name)
                file_path = os.path.join(SAMPLES_DIR, f'{name}.nsv')
                with open(file_path, 'r') as f:
                    expected = f.read()
                self.assertEqual(expected, actual)

    def test_parity(self):
        for name, data in SAMPLES_DATA.items():
            with self.subTest(name=name):
                self.assertEqual(nsv.dumps(data), nsv.dump(data, StringIO()).getvalue())

    def test_any_iterables(self):
        for dumps in (nsv.dumps, lambda data: nsv.dump(data, StringIO()).getvalue()):
            self.assertEqual('a\nb\n\nc\n\n', dumps(iter(row) for row in [['a', 'b'], ['c']]))
            self.assertEqual('a\nc\n\nb\nd\n\n', dumps(zip('ab', 'cd')))

    def _assert_both(self, expected, data):
        self.assertEqual(expected, nsv.dumps(data))
        self.assertEqual(expected, nsv.dump(data, StringIO()).getvalue())

    def test_string_enum(self):
        """Cells are written as their text, even if they format differently."""
        class Color(str, enum.Enum):
            RED = 'red'

        self._assert_both('red\n\n', [[Color.RED]])

    def test_falsy_row(self):
        """Truthiness of a row says nothing about it being empty, e.g. numpy.array([''])."""
        class FalsyRow(list):
            def __bool__(self):
                return False

        self._assert_both('\\\n\n', [FalsyRow([''])])

    def test_non_string_cell(self):
        for cell in (['a'], [], ('a',), 1, None, b'a'):
            with self.subTest(cell=cell):
                with self.assertRaises(TypeError):
                    nsv.dumps([[cell]])
                with self.assertRaises(TypeError):
                    nsv.dump([[cell]], StringIO())


if __name__ == '__main__':
    unittest.main()
