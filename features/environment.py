import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import requests

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5001")
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "valid-token")

_server_proc = None
_server_log = None


def before_all(context):
	context.base_url = BASE_URL
	context.auth_token = AUTH_TOKEN
	# Start mock server only if not already running
	try:
		requests.get(f"{BASE_URL}/health", timeout=0.5)
		return
	except Exception:
		pass

	python_exe = sys.executable
	server_path = str(Path(__file__).resolve().parents[1] / "src" / "mock_server" / "app.py")
	env = os.environ.copy()
	env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src") + os.pathsep + env.get("PYTHONPATH", "")
	env["PYTHONUNBUFFERED"] = "1"
	global _server_proc, _server_log
	log_path = Path(__file__).resolve().parents[1] / "server.log"
	_server_log = open(log_path, "wb")
	_server_proc = subprocess.Popen([python_exe, server_path], env=env, stdout=_server_log, stderr=subprocess.STDOUT)

	# Wait for health
	for _ in range(80):
		if _server_proc.poll() is not None:
			break
		try:
			resp = requests.get(f"{BASE_URL}/health", timeout=0.5)
			if resp.ok:
				return
		except Exception:
			time.sleep(0.25)
	# If we are here, server failed to start; ensure process terminated so tests fail fast
	if _server_proc and _server_proc.poll() is None:
		try:
			_server_proc.terminate()
		except Exception:
			pass


def before_feature(context, feature):
	try:
		requests.post(f"{BASE_URL}/__test/reset", json={"all": True}, timeout=2)
	except Exception:
		pass


def before_scenario(context, scenario):
	try:
		requests.post(f"{BASE_URL}/__test/reset", json={"all": True}, timeout=2)
	except Exception:
		pass


def after_all(context):
	global _server_proc, _server_log
	if _server_proc and _server_proc.poll() is None:
		_server_proc.terminate()
		try:
			_server_proc.wait(timeout=5)
		except Exception:
			_server_proc.kill()
	if _server_log:
		try:
			_server_log.close()
		except Exception:
			pass