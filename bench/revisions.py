"""Full, non-null Git object names in either supported object format."""
import re


def valid_revision(value):
    return (isinstance(value, str) and len(value) in (40, 64)
            and bool(re.fullmatch("[0-9a-f]+", value)) and bool(value.strip("0")))
