def strip_whitespace(v: str | None):
    if v is None:
        return None
    if not isinstance(v, str):
        raise TypeError('Expected a string ')

    return v.strip() or None
