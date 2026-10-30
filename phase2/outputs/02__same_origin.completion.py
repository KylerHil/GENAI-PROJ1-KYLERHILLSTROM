
    if url.scheme == "https":
        return False

    return _same_origin(url)
