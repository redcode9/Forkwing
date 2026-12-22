import importlib
import json


def load(text):
    """Return the add-on functions by name."""
    found = {}
    for name, entry in json.loads(text).items():
        module, function = entry['call'].split(':')
        found[name] = getattr(importlib.import_module(module), function)
    return found
