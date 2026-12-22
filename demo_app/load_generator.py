"""Generate normal demo traffic."""

import argparse
import random
import time
from urllib.request import Request, urlopen


def generate(base_url: str, requests: int = 100, delay: float = 0.05) -> None:
    """Send randomized requests to the demo service."""
    routes = ["/health", "/products", "/cart", "/checkout"]
    for _ in range(requests):
        route = random.choice(routes)
        request = Request(base_url + route, method="POST" if route == "/checkout" else "GET")
        try:
            with urlopen(request, timeout=5):
                pass
        except OSError:
            pass
        time.sleep(delay)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--requests", type=int, default=100)
    args = parser.parse_args()
    generate(args.url, args.requests)

