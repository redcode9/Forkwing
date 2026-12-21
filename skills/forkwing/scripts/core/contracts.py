"""Interpreter for the JSON Schema subset used by the bundled contracts."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(value, schema, path="$"):
    types = {str:"string", int:"integer", bool:"boolean", float:"number",
             list:"array", dict:"object", type(None):"null"}
    kind = types[type(value)]
    allowed = schema.get("type", kind)
    if isinstance(allowed, str):
        allowed = [allowed]
    require(kind in allowed or (kind == "integer" and "number" in allowed), path)
    if "const" in schema:
        require(value == schema["const"] and type(value) is type(schema["const"]), path)
    if "enum" in schema:
        require(value in schema["enum"], path)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            require(key in value, path+"."+key)
        for key, item in value.items():
            check(item, schema.get("properties", {}).get(key, schema.get("additionalProperties", {})), path+"."+key)
    elif isinstance(value, list):
        require(len(value) >= schema.get("minItems", 0), path)
        for index, item in enumerate(value):
            check(item, schema.get("items", {}), f"{path}[{index}]")
    elif isinstance(value, str):
        require(len(value) >= schema.get("minLength", 0), path)
    elif kind in ("integer", "number"):
        require(math.isfinite(value) and value >= schema.get("minimum", value), path)


def validate(name, value):
    check(value, json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text()))
    return value
