import re


def select_field(fields, requested=None):
    """Use an exact field selection, or prefer reflectivity for older callers."""
    names = [field["name"] for field in fields]
    if requested is not None:
        if requested not in names:
            raise ValueError(f"Variable '{requested}' is not available or has unsupported dimensions.")
        return requested
    if not names:
        raise ValueError("No supported numeric variables found in the input file.")
    for preferred in ("DBZ", "reflectivity", "REF"):
        for name in names:
            if name.casefold() == preferred.casefold():
                return name
    return names[0]


def field_filename(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name)).strip("._") or "variable"
