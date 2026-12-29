from .core import load, loads, dump, dumps
from .reader import Reader
from .writer import Writer

__version__ = "0.2.4"

FEATURES = {}

def patch_pandas():
    """Add NSV support to pandas if available in context."""
    import sys
    if 'pandas' not in sys.modules:
        return
    pd = sys.modules['pandas']
    from os import PathLike
    from pandas.io.parsers.readers import STR_NA_VALUES

    bool_values = frozenset({'true', 'false'})

    def _infer_column(col, na_values):
        if col.empty:
            return col.astype(object)
        na_mask = col.isin(na_values)
        col_na = col.where(~na_mask)

        converted = pd.to_numeric(col_na, errors='coerce')
        if not (converted.isna() & col_na.notna()).any():
            try:
                return col_na.astype(float) if converted.dtype == float else converted
            except ValueError:
                pass

        non_na = col_na.dropna()
        if len(non_na) > 0 and non_na.str.lower().isin(bool_values).all():
            as_bool = col_na.map(lambda x: x.lower() == 'true' if pd.notna(x) else x)
            return as_bool if na_mask.any() else as_bool.astype(bool)

        return col_na

    def _cast_column(col, dtype, na_values):
        dtype = pd.api.types.pandas_dtype(dtype)
        col = col.where(~col.isin(na_values))
        if dtype.kind == 'f':
            return col.astype(float).astype(dtype)
        if dtype.kind not in 'biu':
            return col.astype(dtype).where(col.notna())
        nullable = pd.Series([], dtype=dtype).convert_dtypes().dtype
        array = nullable.construct_array_type()._from_sequence_of_strings(col, dtype=nullable)
        return pd.Series(array, index=col.index).astype(dtype)

    def _column_names(row):
        names = [name or f'Unnamed: {i}' for i, name in enumerate(row)]
        seen = set()
        for i, name in enumerate(names):
            n = 0
            while names[i] in seen or n and names[i] in row:
                n += 1
                names[i] = f'{name}.{n}'
            seen.add(names[i])
        return names

    def read_nsv(filepath_or_buffer, dtype=None, encoding='utf-8', keep_default_na=True, header=None):
        if isinstance(header, bool) or header is not None and header < 0:
            raise ValueError('header must be None or a row number, 0 for the first one')
        if isinstance(filepath_or_buffer, (str, PathLike)):
            with open(filepath_or_buffer, 'r', encoding=encoding, newline='') as f:  # CR is data
                data = load(f)
        else:
            data = load(filepath_or_buffer)
        if header is None:
            df = pd.DataFrame(data)
        else:
            df = pd.DataFrame(data[header:]).iloc[1:].reset_index(drop=True)
            df.columns = _column_names(data[header])
        na_values = STR_NA_VALUES if keep_default_na else ()
        for col in df.columns:
            target = dtype.get(col) if isinstance(dtype, dict) else dtype
            if target is None:
                df[col] = _infer_column(df[col], na_values)
            else:
                df[col] = _cast_column(df[col], target, na_values)
        return df

    def to_nsv(self, path_or_buf=None, encoding='utf-8', header=False):
        # Not self.values, that would cast all columns to a common dtype
        cols = [self.iloc[:, i].array for i in range(self.shape[1])]
        data = [['' if pd.isna(v) else str(v) for v in row] for row in zip(*cols)] if cols else [[]] * len(self)
        if header:
            data.insert(0, [str(name) for name in self.columns])

        if path_or_buf is None:
            return dumps(data)
        elif isinstance(path_or_buf, (str, PathLike)):
            encoded = dumps(data).encode(encoding)
            with open(path_or_buf, 'wb') as f:
                f.write(encoded)
        else:
            dump(data, path_or_buf)

    pd.read_nsv = read_nsv
    pd.DataFrame.to_nsv = to_nsv
