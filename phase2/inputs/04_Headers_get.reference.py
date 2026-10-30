        try:
            return self[key]
        except KeyError:
            return default
