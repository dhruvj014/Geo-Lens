"""Benchmark script: measures search latency with and without Redis cache.

Usage: python -m scripts.benchmark
Run from backend/ directory with the FastAPI server running.
"""

import sys
import os
import time
import statistics
import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

API_URL = os.getenv("API_URL", "http://localhost:8000")

QUERIES = [
    "cozy coffee shop to work from",
    "romantic Italian restaurant for a date",
    "dive bar with live music",
    "quiet library with study rooms",
    "outdoor park for jogging",
    "gym with free weights and squat racks",
    "bookstore with reading nook",
    "rooftop bar with city views",
    "family friendly restaurant with kids menu",
    "modern coworking space with fast wifi",
    "brunch spot with good eggs benedict",
    "whiskey bar with rare selections",
    "yoga studio with heated classes",
    "art museum with contemporary exhibitions",
    "farmers market with organic produce",
]

DEFAULT_LOCATION = {"lat": 40.7580, "lng": -73.9855, "radius_km": 5.0}


def run_search(client: httpx.Client, query: str, user_id: int | None = None) -> dict:
    payload = {**DEFAULT_LOCATION, "query": query, "limit": 20}
    if user_id:
        payload["user_id"] = user_id
    start = time.perf_counter()
    resp = client.post(f"{API_URL}/api/search", json=payload)
    wall_ms = (time.perf_counter() - start) * 1000
    resp.raise_for_status()
    data = resp.json()
    return {
        "wall_ms": round(wall_ms, 2),
        "server_ms": data["metrics"]["total_ms"],
        "cache_hit": data["metrics"]["cache_hit"],
        "results": data["metrics"]["results_returned"],
        "candidates": data["metrics"]["total_candidates"],
    }


def flush_cache(client: httpx.Client):
    """Flush Redis search cache via a direct Redis command (requires redis-cli)."""
    import subprocess
    try:
        subprocess.run(["redis-cli", "KEYS", "search:*"], capture_output=True)
        subprocess.run(
            ["redis-cli", "--scan", "--pattern", "search:*"],
            capture_output=True,
        )
        # Simple approach: just make unique queries to avoid cache
    except FileNotFoundError:
        pass


def main():
    print(f"Benchmarking against {API_URL}")
    print(f"Queries: {len(QUERIES)}")
    print("=" * 60)

    client = httpx.Client(timeout=30)

    # --- Cold run (no cache) ---
    print("\n--- COLD RUN (no cache) ---")
    cold_times = []
    cold_server_times = []
    for q in QUERIES:
        # Add timestamp to bust cache
        unique_q = f"{q} {time.time()}"
        result = run_search(client, unique_q, user_id=1)
        cold_times.append(result["wall_ms"])
        cold_server_times.append(result["server_ms"])
        print(f"  [{result['wall_ms']:7.1f}ms wall | {result['server_ms']:7.1f}ms server] "
              f"({result['candidates']} candidates -> {result['results']} results) {q}")

    print(f"\n  Wall time  - p50: {statistics.median(cold_times):.1f}ms | "
          f"p95: {sorted(cold_times)[int(len(cold_times) * 0.95)]:.1f}ms | "
          f"mean: {statistics.mean(cold_times):.1f}ms")
    print(f"  Server time - p50: {statistics.median(cold_server_times):.1f}ms | "
          f"p95: {sorted(cold_server_times)[int(len(cold_server_times) * 0.95)]:.1f}ms | "
          f"mean: {statistics.mean(cold_server_times):.1f}ms")

    # --- Warm run (cached) ---
    print("\n--- WARM RUN (cached) ---")
    warm_times = []
    warm_server_times = []
    for q in QUERIES:
        result = run_search(client, q, user_id=1)
        # Second call should hit cache
        result = run_search(client, q, user_id=1)
        warm_times.append(result["wall_ms"])
        warm_server_times.append(result["server_ms"])
        hit = "HIT" if result["cache_hit"] else "MISS"
        print(f"  [{result['wall_ms']:7.1f}ms wall | {result['server_ms']:7.1f}ms server] "
              f"[{hit}] {q}")

    print(f"\n  Wall time  - p50: {statistics.median(warm_times):.1f}ms | "
          f"p95: {sorted(warm_times)[int(len(warm_times) * 0.95)]:.1f}ms | "
          f"mean: {statistics.mean(warm_times):.1f}ms")
    print(f"  Server time - p50: {statistics.median(warm_server_times):.1f}ms | "
          f"p95: {sorted(warm_server_times)[int(len(warm_server_times) * 0.95)]:.1f}ms | "
          f"mean: {statistics.mean(warm_server_times):.1f}ms")

    # --- Speedup ---
    speedup = statistics.mean(cold_times) / max(statistics.mean(warm_times), 0.1)
    print(f"\n{'=' * 60}")
    print(f"Cache speedup: {speedup:.1f}x")
    print(f"Cold mean: {statistics.mean(cold_times):.1f}ms -> Warm mean: {statistics.mean(warm_times):.1f}ms")

    client.close()


if __name__ == "__main__":
    main()
