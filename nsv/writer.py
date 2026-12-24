from typing import Iterable

class Writer:
    def __init__(self, file_obj):
        self._file_obj = file_obj

    def write_row(self, row: Iterable[str]):
        lines = [Writer.escape(cell) for cell in row]
        lines.append('\n')  # join terminates the cells, this terminates the row
        self._file_obj.write('\n'.join(lines))

    def write_rows(self, rows: Iterable[Iterable[str]]):
        for row in rows:
            self.write_row(row)

    @staticmethod
    def escape(s):
        if s == '':
            return '\\'
        if '\n' in s or '\\' in s:
            return s.replace("\\", "\\\\").replace("\n", "\\n")  # i know
        return s
