"""Slack and console alert delivery."""

import json
import sys
from urllib.request import Request, urlopen


def send_alert(message: str, webhook_url: str | None = None) -> None:
    """Send a Slack message or fall back to stderr."""
    if not webhook_url:
        print(message, file=sys.stderr)
        return
    payload = json.dumps({"text": message}).encode()
    request = Request(webhook_url, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=10):
        return

