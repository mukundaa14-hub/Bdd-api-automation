import os
import json
from pathlib import Path
import yaml
import requests
import colorlog
import logging
from behave.model import Scenario


def _load_config(selected_env: str) -> dict:
	project_root = Path(__file__).resolve().parent.parent
	config_path = project_root / "config" / "config.yml"
	with open(config_path, "r", encoding="utf-8") as cfg_file:
		all_envs = yaml.safe_load(cfg_file)
	if selected_env not in all_envs:
		raise ValueError(f"Environment '{selected_env}' not found in config/config.yml")
	return all_envs[selected_env]


def _setup_logger() -> logging.Logger:
	logger = logging.getLogger("behave.api")
	if not logger.handlers:
		handler = colorlog.StreamHandler()
		formatter = colorlog.ColoredFormatter(
			"%(log_color)s[%(levelname)s]%(reset)s %(message_log_color)s%(message)s",
			log_colors={
				"DEBUG": "cyan",
				"INFO": "green",
				"WARNING": "yellow",
				"ERROR": "red",
				"CRITICAL": "bold_red",
			},
			secondary_log_colors={
				"message": {
					"DEBUG": "white",
					"INFO": "white",
					"WARNING": "yellow",
					"ERROR": "red",
					"CRITICAL": "bold_red",
				},
			},
		)
		handler.setFormatter(formatter)
		logger.addHandler(handler)
		logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
	return logger


def before_all(context):
	selected_env = context.config.userdata.get("env", "default")
	cfg = _load_config(selected_env)
	base_url = os.getenv("BASE_URL", cfg.get("base_url"))
	timeout_seconds = int(cfg.get("timeout_seconds", 10))
	default_headers = cfg.get("headers", {})

	context.project_root = Path(__file__).resolve().parent.parent
	context.base_url = base_url.rstrip("/")
	context.timeout_seconds = timeout_seconds
	context.logger = _setup_logger()

	session = requests.Session()
	session.headers.update(default_headers)

	api_key = os.getenv("API_KEY")
	api_key_header = os.getenv("API_KEY_HEADER", "x-api-key")
	if api_key:
		context.logger.info("API key detected: enabling authenticated scenarios")
		session.headers.update({api_key_header: api_key})
	else:
		context.logger.warning("No API key set. Scenarios tagged @requires_key will be skipped.")

	context.session = session
	context.vars = {}
	context.api_key_present = bool(api_key)

	context.logger.info(f"Base URL: {context.base_url}")
	context.logger.info(f"Timeout: {context.timeout_seconds}s")


def before_scenario(context, scenario: Scenario):
	if "requires_key" in scenario.tags and not context.api_key_present:
		scenario.skip(reason="API key not configured")
		return
	context.request_headers = {}
	context.request_body = None
	context.query_params = {}
	context.response = None
	context.response_json = None
	context.elapsed_ms = None


def after_scenario(context, scenario):
	# No special teardown required for ReqRes scenarios
	pass