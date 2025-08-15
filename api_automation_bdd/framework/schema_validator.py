from __future__ import annotations

from typing import Any, Dict

from jsonschema import Draft202012Validator


def validate_json_schema(instance: Dict[str, Any], schema: Dict[str, Any]) -> None:
	validator = Draft202012Validator(schema)
	errors = sorted(validator.iter_errors(instance), key=lambda e: e.path)
	if errors:
		messages = [f"{'/'.join([str(p) for p in e.path])}: {e.message}" for e in errors]
		raise AssertionError("Schema validation errors: \n" + "\n".join(messages))