from __future__ import annotations

from typing import Any

from framework.bdd_env import before_all as core_before_all
from framework.bdd_env import after_all as core_after_all
from framework.bdd_env import after_step as core_after_step
from framework.config_loader import get_domain_base_url
from domains.education.clients.education_client import EducationClient


def before_all(context: Any) -> None:
	core_before_all(context)
	cfg = context.config_data["education"]
	context.education_client = EducationClient(
		base_url=get_domain_base_url(context.config_data, "education"),
		timeout_seconds=float(cfg.get("timeout_seconds", 5)),
	)


def after_all(context: Any) -> None:
	core_after_all(context)


def after_step(context: Any, step: Any) -> None:
	core_after_step(context, step)