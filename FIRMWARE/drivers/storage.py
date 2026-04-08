"""Simple JSON file storage driver."""

try:
    import ujson as json
except ImportError:
    import json


class StorageDriver:
    def __init__(self, path):
        self.path = path
        self._cache = None

    def load(self, default=None):
        if default is None:
            default = {}
        try:
            with open(self.path, "r") as fp:
                self._cache = json.load(fp)
        except OSError:
            self._cache = dict(default)
        except ValueError:
            self._cache = dict(default)
        return self._cache

    def save(self, data):
        self._cache = dict(data)
        with open(self.path, "w") as fp:
            json.dump(self._cache, fp)
        return True

    def all(self):
        if self._cache is None:
            self.load({})
        return self._cache

    def get(self, key, default=None):
        data = self.all()
        return data.get(key, default)

    def set(self, key, value):
        data = self.all()
        data[key] = value
        self.save(data)
