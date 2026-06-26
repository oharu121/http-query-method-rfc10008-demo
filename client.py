"""
HTTP QUERY Method — Python Client Demo
=======================================
Shows how to use httpx to send QUERY requests programmatically.

Run:  uv run python client.py
"""

from __future__ import annotations

import httpx
import json

import os
BASE = os.environ.get("BASE_URL", "http://localhost:8000")

# The complex search query that motivates QUERY over GET
SEARCH_QUERY = {
    "categories": ["laptops", "phones"],
    "price": {"min": 500, "max": 2000},
    "tags": ["pro"],
    "min_rating": 4.5,
    "in_stock": True,
    "near": {"lat": 35.68, "lng": 139.76, "radius_deg": 1.0},
    "sort": {"field": "price", "order": "desc"},
}


def pp(label: str, response: httpx.Response) -> None:
    """Pretty-print response with key headers."""
    print(f"\n{'=' * 60}")
    print(f" {label}")
    print(f"{'=' * 60}")
    print(f"  Status:  {response.status_code}")
    for h in ["X-Search-Method", "X-Cache", "X-Note", "Accept-Query"]:
        if v := response.headers.get(h):
            print(f"  {h}: {v}")
    data = response.json()
    if "results" in data:
        print(f"  Total:   {data['total']} matches")
        for p in data["results"]:
            print(f"    - {p['name']:30s}  ¥{p['price']:,}  {'✓' if p['in_stock'] else '✗'}")
    else:
        print(f"  Body: {json.dumps(data, indent=2)}")


def main() -> None:
    with httpx.Client(base_url=BASE) as client:
        # ── 1. GET — flat query params ──
        resp = client.get("/products/search", params={
            "categories": "laptops,phones",
            "price_min": 500,
            "price_max": 2000,
            "tags": "pro",
            "min_rating": 4.5,
            "in_stock": "true",
            "near_lat": 35.68,
            "near_lng": 139.76,
            "near_radius": 1.0,
            "sort_field": "price",
            "sort_order": "desc",
        })
        pp("GET /products/search?... (flat query string)", resp)
        print(f"\n  → URL was: {resp.request.url}")
        print(f"  → URL length: {len(str(resp.request.url))} chars")

        # ── 2. POST — structured body, wrong semantics ──
        resp = client.post(
            "/products/search",
            json=SEARCH_QUERY,
        )
        pp("POST /products/search (structured body, but NOT safe/idempotent)", resp)

        # ── 3. QUERY — the RFC 10008 way ──
        # httpx supports custom methods via request()
        resp = client.request(
            "QUERY",
            "/products/search",
            content=json.dumps(SEARCH_QUERY),
            headers={"Content-Type": "application/json"},
        )
        pp("QUERY /products/search (safe + idempotent + cacheable ✓)", resp)

        # ── 4. QUERY again — demonstrate cacheability ──
        resp = client.request(
            "QUERY",
            "/products/search",
            content=json.dumps(SEARCH_QUERY),
            headers={"Content-Type": "application/json"},
        )
        pp("QUERY /products/search (same query → cache HIT)", resp)

        # ── 5. QUERY with different filters — cache MISS ──
        different_query = {
            "categories": ["audio"],
            "price": {"max": 300},
            "in_stock": True,
        }
        resp = client.request(
            "QUERY",
            "/products/search",
            content=json.dumps(different_query),
            headers={"Content-Type": "application/json"},
        )
        pp("QUERY /products/search (different query → cache MISS)", resp)

        # ── 6. Error handling per RFC 10008 ──
        print(f"\n{'=' * 60}")
        print(f" RFC 10008 Error Handling")
        print(f"{'=' * 60}")

        # No Content-Type → 400
        resp = client.request("QUERY", "/products/search", content='{"categories":["laptops"]}')
        print(f"\n  No Content-Type → {resp.status_code}: {resp.json()['error']}")

        # Wrong Content-Type → 415
        resp = client.request(
            "QUERY", "/products/search",
            content="find laptops",
            headers={"Content-Type": "text/plain"},
        )
        print(f"  Wrong Content-Type → {resp.status_code}: {resp.json()['error']}")
        print(f"    Accept-Query header: {resp.headers.get('Accept-Query')}")

        # Bad JSON → 422
        resp = client.request(
            "QUERY", "/products/search",
            content="{bad json}",
            headers={"Content-Type": "application/json"},
        )
        print(f"  Malformed JSON → {resp.status_code}: {resp.json()['error']}")


if __name__ == "__main__":
    main()
