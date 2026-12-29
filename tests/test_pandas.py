import pathlib
import tempfile
import unittest
from io import StringIO

import pandas as pd
import numpy as np

import nsv


def setUpModule():
    nsv.patch_pandas()


class TestReadNsvTypeInference(unittest.TestCase):
    """read_nsv should infer types the same way read_csv does."""

    def _compare_with_csv(self, rows):
        """Assert that read_nsv produces the same dtypes and values as read_csv."""
        nsv_str = nsv.dumps(rows)
        csv_str = '\n'.join(','.join(row) for row in rows) + '\n'

        nsv_df = pd.read_nsv(StringIO(nsv_str))
        csv_df = pd.read_csv(StringIO(csv_str), header=None)

        self.assertEqual(list(nsv_df.dtypes), list(csv_df.dtypes),
                         f"dtype mismatch for rows={rows}")
        pd.testing.assert_frame_equal(nsv_df, csv_df)

    def test_integers(self):
        self._compare_with_csv([['1', '2'], ['3', '4']])

    def test_floats(self):
        self._compare_with_csv([['1.5', '2.5'], ['3.5', '4.5']])

    def test_mixed_int_float(self):
        self._compare_with_csv([['1', '2.5'], ['3', '4.5']])

    def test_strings(self):
        self._compare_with_csv([['hello', 'world'], ['foo', 'bar']])

    def test_mixed_numeric_and_string(self):
        self._compare_with_csv([['123', 'abc'], ['456', 'def']])

    def test_empty_fields_in_numeric_column(self):
        self._compare_with_csv([['1', 'a'], ['', 'b'], ['3', 'c']])

    def test_scientific_notation(self):
        self._compare_with_csv([['1.23e5', '4.56e-2'], ['7.89e1', '0.12e3']])

    def test_negative_numbers(self):
        self._compare_with_csv([['-1', '-2.5'], ['3', '4.5']])

    def test_all_empty(self):
        self._compare_with_csv([['', ''], ['', '']])


class TestReadNsvNullInference(unittest.TestCase):
    """read_nsv should treat the same strings as NaN that read_csv does."""

    def _compare_with_csv(self, rows):
        nsv_str = nsv.dumps(rows)
        csv_str = '\n'.join(','.join(row) for row in rows) + '\n'
        nsv_df = pd.read_nsv(StringIO(nsv_str))
        csv_df = pd.read_csv(StringIO(csv_str), header=None)
        self.assertEqual(list(nsv_df.dtypes), list(csv_df.dtypes),
                         f"dtype mismatch for rows={rows}")
        pd.testing.assert_frame_equal(nsv_df, csv_df)

    def test_na_string_in_numeric_column(self):
        self._compare_with_csv([['NA', '1'], ['2', '3']])

    def test_nan_string_in_numeric_column(self):
        self._compare_with_csv([['NaN', '1'], ['2', '3']])

    def test_nan_lowercase_in_numeric_column(self):
        self._compare_with_csv([['nan', '1'], ['2', '3']])

    def test_null_string_in_numeric_column(self):
        self._compare_with_csv([['null', '1'], ['2', '3']])

    def test_none_string_in_numeric_column(self):
        self._compare_with_csv([['None', '1'], ['2', '3']])

    def test_na_string_in_string_column(self):
        self._compare_with_csv([['hello', 'NA'], ['world', 'there']])

    def test_all_na_column(self):
        self._compare_with_csv([['NA', 'a'], ['NaN', 'b'], ['null', 'c']])


class TestReadNsvBoolInference(unittest.TestCase):
    """read_nsv should infer bool columns the same way read_csv does."""

    def _compare_with_csv(self, rows):
        nsv_str = nsv.dumps(rows)
        csv_str = '\n'.join(','.join(row) for row in rows) + '\n'
        nsv_df = pd.read_nsv(StringIO(nsv_str))
        csv_df = pd.read_csv(StringIO(csv_str), header=None)
        self.assertEqual(list(nsv_df.dtypes), list(csv_df.dtypes),
                         f"dtype mismatch for rows={rows}")
        pd.testing.assert_frame_equal(nsv_df, csv_df)

    def test_bool_true_false(self):
        self._compare_with_csv([['True', 'False'], ['True', 'False']])

    def test_bool_lowercase(self):
        self._compare_with_csv([['true', 'false'], ['true', 'false']])

    def test_bool_uppercase(self):
        self._compare_with_csv([['TRUE', 'FALSE'], ['TRUE', 'FALSE']])

    def test_bool_mixed_case(self):
        self._compare_with_csv([['True', 'false'], ['FALSE', 'True']])

    def test_bool_with_na(self):
        # NA mixed in: read_csv returns object with Python bools and nan
        self._compare_with_csv([['True', 'a'], ['NA', 'b'], ['False', 'c']])

    def test_not_bool_T_F(self):
        # 'T'/'F' are NOT inferred as bool by read_csv
        self._compare_with_csv([['T', 'F'], ['T', 'F']])


class TestReadNsvDtype(unittest.TestCase):
    """read_nsv should support explicit dtype parameter."""

    def test_dtype_str_suppresses_inference(self):
        data = [['123', '456'], ['789', '012']]
        nsv_str = nsv.dumps(data)
        df = pd.read_nsv(StringIO(nsv_str), dtype=str)
        for col in df.columns:
            self.assertFalse(pd.api.types.is_numeric_dtype(df[col]))
        self.assertEqual(df.iloc[0, 0], '123')

    def test_dtype_per_column(self):
        data = [['123', '4.5'], ['789', '6.7']]
        nsv_str = nsv.dumps(data)
        df = pd.read_nsv(StringIO(nsv_str), dtype={0: float, 1: str})
        self.assertTrue(pd.api.types.is_float_dtype(df[0]))
        self.assertFalse(pd.api.types.is_numeric_dtype(df[1]))

    def test_dtype_same_as_read_csv(self):
        for dtype, cells in [
            (bool, ['True', 'false']), (bool, ['1', '0']), ('boolean', ['TRUE', 'NA']),
            (int, ['1', '2.0']), ('int8', ['1', '2']), ('uint8', ['1', '2']), ('Int64', ['9007199254740993', '']),
            (float, ['1.5', 'NA']), ('Float64', ['1.5', '']),
            (str, ['007', 'NA']), ('string', ['007', '']), (object, ['007', 'NA']), ('category', ['a', 'NA']),
        ]:
            with self.subTest(dtype=dtype, cells=cells):
                nsv_df = pd.read_nsv(StringIO(nsv.dumps([[cell, '1'] for cell in cells])), dtype={0: dtype})
                csv_df = pd.read_csv(StringIO('\n'.join(cell + ',1' for cell in cells)), header=None, dtype={0: dtype})
                pd.testing.assert_frame_equal(nsv_df, csv_df)

    def test_keep_default_na(self):
        rows = [['NA', '1', 'NA', 'true'], ['', '2', '3', '']]
        csv_str = '\n'.join(','.join(row) for row in rows)
        for options in [{}, {'dtype': str}, {'dtype': {0: 'string', 1: 'Int64'}}]:
            for keep_default_na in (True, False):
                with self.subTest(options=options, keep_default_na=keep_default_na):
                    nsv_df = pd.read_nsv(StringIO(nsv.dumps(rows)), keep_default_na=keep_default_na, **options)
                    csv_df = pd.read_csv(StringIO(csv_str), header=None, keep_default_na=keep_default_na, **options)
                    pd.testing.assert_frame_equal(nsv_df, csv_df)
        df = pd.read_nsv(StringIO(nsv.dumps(rows)), dtype=str, keep_default_na=False)
        self.assertEqual(df.values.tolist(), rows)

    def test_header(self):
        for rows, options in [
            ([['a', 'b'], ['1', 'x']], {}), ([['a', 'b']], {}), ([['a', 'b', 'c'], ['1'], ['2', 'x']], {}),
            ([['a', 'a', 'a.1', ''], ['1', '2', '3', '4']], {}), ([['x', 'y'], ['a', 'b'], ['1', '2']], {'header': 1}),
            ([['a', 'b'], ['007', '2']], {'dtype': {'a': str}}), ([['NA', 'b'], ['NA', '']], {'keep_default_na': False}),
        ]:
            with self.subTest(rows=rows, options=options):
                options = {'header': 0, **options}
                nsv_df = pd.read_nsv(StringIO(nsv.dumps(rows)), **options)
                csv_df = pd.read_csv(StringIO('\n'.join(','.join(row) for row in rows)), **options)
                pd.testing.assert_frame_equal(nsv_df, csv_df.reset_index(drop=True))

    def test_header_roundtrip(self):
        df = pd.DataFrame({'id': [1, 2], 'name': ['x', None]})
        pd.testing.assert_frame_equal(df, pd.read_nsv(StringIO(df.to_nsv(header=True)), header=0))

    def test_invalid_header_raises(self):
        for header in (True, False, -1):
            with self.subTest(header=header):
                self.assertRaises(ValueError, pd.read_nsv, StringIO('a\n\n1\n\n'), header=header)
        self.assertRaises(ValueError, pd.read_nsv, StringIO('a\n\n1\n2\n\n'), header=0)  # more cells than names

    def test_dtype_mismatch_raises(self):
        for dtype, cell in [
            (bool, 'NA'), (bool, 'yes'), (bool, '2'), (int, 'NA'), (int, '1.5'), ('int8', '300'), ('Int64', 'x'),
        ]:
            with self.subTest(dtype=dtype, cell=cell):
                with self.assertRaises((TypeError, ValueError)):
                    pd.read_nsv(StringIO(nsv.dumps([['1'], [cell]])), dtype=dtype)

    def test_dtype_nullable_integer(self):
        # pandas < 1.4 cannot cast strings to Int64
        df = pd.read_nsv(StringIO(nsv.dumps([['9007199254740993'], ['2']])), dtype='Int64')
        self.assertEqual(df[0].tolist(), [2**53 + 1, 2])


class TestToNsv(unittest.TestCase):
    """to_nsv should handle non-string types gracefully."""

    def test_roundtrip_integers(self):
        df = pd.DataFrame({0: [1, 2, 3], 1: [4, 5, 6]})
        nsv_str = df.to_nsv()
        self.assertIsInstance(nsv_str, str)
        df2 = pd.read_nsv(StringIO(nsv_str))
        pd.testing.assert_frame_equal(df, df2)

    def test_roundtrip_floats(self):
        df = pd.DataFrame({0: [1.5, 2.5], 1: [3.5, 4.5]})
        nsv_str = df.to_nsv()
        df2 = pd.read_nsv(StringIO(nsv_str))
        pd.testing.assert_frame_equal(df, df2)

    def test_roundtrip_floats_exact(self):
        df = pd.DataFrame({0: np.random.RandomState(0).rand(1000)})
        df2 = pd.read_nsv(StringIO(df.to_nsv()))
        self.assertEqual(df[0].tolist(), df2[0].tolist())

    def test_roundtrip_mixed(self):
        df = pd.DataFrame({0: [1, 2], 1: ['x', 'y']})
        nsv_str = df.to_nsv()
        df2 = pd.read_nsv(StringIO(nsv_str))
        pd.testing.assert_frame_equal(df, df2)

    def test_nan_becomes_empty(self):
        df = pd.DataFrame({'a': [1.0, float('nan'), 3.0]})
        nsv_str = df.to_nsv()
        rows = nsv.loads(nsv_str)
        self.assertEqual(rows[1], [''])

    def test_integers_next_to_floats(self):
        # 2**53 + 1 is the first integer float64 cannot represent
        df = pd.DataFrame({0: [2**53 + 1, 2], 1: [0.5, 1.5]})
        nsv_str = df.to_nsv()
        self.assertEqual(nsv.loads(nsv_str), [['9007199254740993', '0.5'], ['2', '1.5']])
        pd.testing.assert_frame_equal(df, pd.read_nsv(StringIO(nsv_str)))

    def test_header(self):
        df = pd.DataFrame({'a': ['x'], 1: [2]})
        self.assertEqual(nsv.loads(df.to_nsv()), [['x', '2']])
        self.assertEqual(nsv.loads(df.to_nsv(header=True)), [['a', '1'], ['x', '2']])
        self.assertEqual(nsv.loads(df[:0].to_nsv(header=True)), [['a', '1']])

    def test_unknown_argument_raises(self):
        self.assertRaises(TypeError, pd.DataFrame().to_nsv, sep=',')
        self.assertRaises(TypeError, pd.read_nsv, StringIO('a\n\n'), sep=',')

    def test_no_columns(self):
        self.assertEqual(pd.DataFrame(index=range(2)).to_nsv(), '\n\n')

    def test_file_newlines_untouched(self):
        df = pd.DataFrame([['a\rb', 'c'], ['d', 'e\r\nf']])
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d, 'cr.nsv')
            df.to_nsv(path)
            with open(path, 'rb') as f:
                self.assertEqual(f.read(), b'a\rb\nc\n\nd\ne\r\\nf\n\n')
            pd.testing.assert_frame_equal(df, pd.read_nsv(path))

    def test_file_encoding(self):
        df = pd.DataFrame([['é']])
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d, 'encoded.nsv')
            for encoding, expected in [('utf-8', b'\xc3\xa9\n\n'), ('latin-1', b'\xe9\n\n')]:
                df.to_nsv(path, encoding=encoding)
                self.assertEqual(path.read_bytes(), expected)
                pd.testing.assert_frame_equal(df, pd.read_nsv(path, encoding=encoding))
            self.assertRaises(UnicodeEncodeError, df.to_nsv, path, encoding='ascii')
            self.assertEqual(path.read_bytes(), expected)


if __name__ == '__main__':
    unittest.main()
