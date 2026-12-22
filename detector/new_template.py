"""First-seen template detector."""


class NewTemplateDetector:
    """Track templates and report first-seen events."""

    def __init__(self) -> None:
        self.seen: set[str] = set()

    def check(self, template_id: str, level: str) -> dict[str, object] | None:
        """Return an anomaly payload for an unseen template."""
        if template_id in self.seen:
            return None
        self.seen.add(template_id)
        return {"template_id": template_id, "severity": "high" if level in {"ERROR", "CRITICAL"} else "low"}

