        q = QueryParams()
        q._dict = dict(self._dict)
        q._dict.pop(str(key), None)
        return q
