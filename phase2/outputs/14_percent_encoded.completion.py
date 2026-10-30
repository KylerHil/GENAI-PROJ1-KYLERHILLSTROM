
    if safe:
        return string.translate(safe)
    return "".join(map(str, safe))
