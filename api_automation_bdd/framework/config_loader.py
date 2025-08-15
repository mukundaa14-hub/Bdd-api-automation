from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

import yaml


def _deep_merge_dicts(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
	"""Recursively merge two dictionaries. Values from override take precedence.

	This function mutates a copy of base and returns it.
	"""
	result: Dict[str, Any] = dict(base)
	for key, override_value in override.items():
		if (
			key in result
			and isinstance(result[key], dict)
			and isinstance(override_value, dict)
		):
			result[key] = _deep_merge_dicts(result[key], override_value)
		else:
			result[key] = override_value
	return result


def _project_root() -> Path:
	return Path(__file__).resolve().parents[1]


def load_config(env_name: str | None = None) -> Dict[str, Any]:
	"""Load base config and optionally merge environment-specific overrides.

	The configuration files live under `config/` relative to the project root.
	- base.yml is always loaded
	- <env>.yml is merged on top if provided and exists
	"""
	root = _project_root()
	config_dir = root / "config"
	base_path = config_dir / "base.yml"
	if not base_path.exists():
		raise FileNotFoundError(f"Missing base config: {base_path}")

	with base_path.open("r", encoding="utf-8") as f:
		config: Dict[str, Any] = yaml.safe_load(f) or {}

	resolved_env = (env_name or os.environ.get("TEST_ENV") or "dev").strip()
	candidate_env_path = config_dir / f"{resolved_env}.yml"
	if candidate_env_path.exists():
		with candidate_env_path.open("r", encoding="utf-8") as f:
			overlay = yaml.safe_load(f) or {}
			config = _deep_merge_dicts(config, overlay)

	return config


def get_domain_base_url(config: Dict[str, Any], domain_key: str) -> str:
	"""Fetch the base_url for a given domain (e.g., 'delivery')."""
	try:
		return str(config[domain_key]["base_url"]).rstrip("/")
	except Exception as exc:
		raise KeyError(
			f"Base URL for domain '{domain_key}' not found in configuration"
		) from exc