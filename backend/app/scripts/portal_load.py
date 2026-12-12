import argparse
import math
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import httpx

from app.core.config import settings

ROUTES = ("dashboard", "attendance", "assignments", "grades")


def run(base_url: str, requests_per_route: int, workers: int) -> None:
    with httpx.Client(base_url=base_url, timeout=15) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "tenant_slug": "demo-a",
                "username": "A-FIC-001",
                "password": settings.demo_password,
            },
        )
        response.raise_for_status()
        auth = {"Authorization": "Bearer " + response.json()["access_token"]}

        def request(route: str) -> float:
            start = perf_counter()
            client.get(f"/api/v1/me/{route}", headers=auth).raise_for_status()
            return (perf_counter() - start) * 1000

        with ThreadPoolExecutor(max_workers=workers) as executor:
            for route in ROUTES:
                request(route)
                timings = sorted(executor.map(request, [route] * requests_per_route))
                p95 = timings[math.ceil(len(timings) * 0.95) - 1]
                print(
                    f"{route}: n={len(timings)} workers={workers} "
                    f"p95={p95:.1f}ms max={timings[-1]:.1f}ms"
                )
                if p95 >= 500:
                    raise SystemExit(f"{route} exceeded the 500 ms p95 target")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure the four seeded Student Portal read routes"
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.requests < 1 or args.workers < 1:
        parser.error("requests and workers must be positive")
    run(args.base_url, args.requests, args.workers)


if __name__ == "__main__":
    main()
