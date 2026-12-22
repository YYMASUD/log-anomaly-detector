"""Optional Ollama summary integration."""

import json
from urllib.request import Request, urlopen


def summarize(report: str, enabled: bool = False, endpoint: str = "http://localhost:11434/api/generate") -> str | None:
    """Ask a local Ollama model for a summary only when explicitly enabled."""
    if not enabled:
        return None
    request = Request(endpoint, data=json.dumps({"model": "llama3.2", "prompt": report, "stream": False}).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        return str(json.loads(response.read()).get("response", ""))

