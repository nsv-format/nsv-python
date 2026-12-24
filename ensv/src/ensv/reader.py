from nsv.reader import Reader as NSVReader


class Reader:
    def __init__(self, file_obj):
        self._inner = NSVReader(file_obj)
        self.meta = []
        for row in self._inner:
            if not row:
                break
            self.meta.append(row)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._inner)
