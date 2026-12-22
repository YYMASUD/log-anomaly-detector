"""Rolling z-score spike detector."""

from statistics import mean, pstdev


def z_score(history: list[float], current: float) -> float:
    """Calculate a safe population z-score."""
    if len(history) < 2:
        return 0.0
    deviation = pstdev(history)
    return 0.0 if deviation == 0 else (current - mean(history)) / deviation


def is_spike(history: list[float], current: float, threshold: float = 4.0, minimum: int = 3) -> bool:
    """Return true when a count is both meaningful and above the z threshold."""
    return current >= minimum and z_score(history, current) > threshold

