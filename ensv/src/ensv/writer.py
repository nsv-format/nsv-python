from nsv.writer import Writer as NSVWriter


class Writer:
    def __init__(self, file_obj):
        self._inner = NSVWriter(file_obj)

    def write_meta(self, meta):
        self._inner.write_rows(meta)
        self._inner.write_row([])

    def write_row(self, row):
        self._inner.write_row(row)

    def write_rows(self, rows):
        self._inner.write_rows(rows)
