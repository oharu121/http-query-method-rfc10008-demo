"""
HTTP QUERY Method Demo Server (RFC 10008)
==========================================
Demonstrates the new HTTP QUERY method alongside GET and POST
for a product catalog search API.

QUERY = safe + idempotent + request body  (the best of GET and POST)

Run:  uv run uvicorn server:app --reload
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

# ---------------------------------------------------------------------------
# Sample data — 20 products across categories
# ---------------------------------------------------------------------------
PRODUCTS: list[dict[str, Any]] = [
    {"id": 1,  "name": "MacBook Pro 16\"",       "category": "laptops",      "tags": ["apple", "pro", "m4"],           "price": 2499, "rating": 4.8, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 2,  "name": "ThinkPad X1 Carbon",     "category": "laptops",      "tags": ["lenovo", "business", "light"],   "price": 1649, "rating": 4.6, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 3,  "name": "Dell XPS 15",            "category": "laptops",      "tags": ["dell", "creator", "oled"],       "price": 1899, "rating": 4.5, "in_stock": False, "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 4,  "name": "iPhone 16 Pro",          "category": "phones",       "tags": ["apple", "pro", "5g"],            "price": 1199, "rating": 4.7, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 5,  "name": "Galaxy S25 Ultra",       "category": "phones",       "tags": ["samsung", "flagship", "5g"],     "price": 1299, "rating": 4.6, "in_stock": True,  "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 6,  "name": "Pixel 9 Pro",            "category": "phones",       "tags": ["google", "ai", "camera"],        "price": 999,  "rating": 4.5, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 7,  "name": "AirPods Pro 3",          "category": "audio",        "tags": ["apple", "anc", "wireless"],      "price": 249,  "rating": 4.8, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 8,  "name": "Sony WH-1000XM6",        "category": "audio",        "tags": ["sony", "anc", "over-ear"],       "price": 349,  "rating": 4.9, "in_stock": False, "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 9,  "name": "iPad Pro 13\"",           "category": "tablets",      "tags": ["apple", "pro", "m4"],            "price": 1299, "rating": 4.7, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 10, "name": "Galaxy Tab S10",          "category": "tablets",      "tags": ["samsung", "amoled", "s-pen"],    "price": 999,  "rating": 4.4, "in_stock": True,  "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 11, "name": "Apple Watch Ultra 3",     "category": "wearables",    "tags": ["apple", "rugged", "gps"],        "price": 799,  "rating": 4.6, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 12, "name": "Kindle Scribe 2",         "category": "tablets",      "tags": ["amazon", "e-ink", "stylus"],     "price": 399,  "rating": 4.3, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 13, "name": "Steam Deck OLED 2",       "category": "gaming",       "tags": ["valve", "portable", "oled"],     "price": 649,  "rating": 4.7, "in_stock": False, "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 14, "name": "PS5 Pro",                 "category": "gaming",       "tags": ["sony", "console", "8k"],         "price": 699,  "rating": 4.5, "in_stock": True,  "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 15, "name": "LG OLED C4 65\"",         "category": "displays",     "tags": ["lg", "oled", "4k", "tv"],        "price": 1799, "rating": 4.8, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 16, "name": "Studio Display",          "category": "displays",     "tags": ["apple", "5k", "thunderbolt"],    "price": 1599, "rating": 4.2, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 17, "name": "Dyson Zone 2",            "category": "audio",        "tags": ["dyson", "anc", "air-purifier"],  "price": 699,  "rating": 3.9, "in_stock": True,  "coords": {"lat": 34.69, "lng": 135.50}},
    {"id": 18, "name": "Raspberry Pi 6",          "category": "dev-boards",   "tags": ["rpi", "arm", "linux"],           "price": 65,   "rating": 4.6, "in_stock": True,  "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 19, "name": "Framework Laptop 16",     "category": "laptops",      "tags": ["framework", "modular", "right-to-repair"], "price": 1399, "rating": 4.7, "in_stock": True, "coords": {"lat": 35.68, "lng": 139.76}},
    {"id": 20, "name": "Nothing Phone 3",         "category": "phones",       "tags": ["nothing", "glyph", "unique"],    "price": 599,  "rating": 4.3, "in_stock": True,  "coords": {"lat": 34.69, "lng": 135.50}},
]

# ---------------------------------------------------------------------------
# Search engine — filters products based on structured query
# ---------------------------------------------------------------------------

def search_products(query: dict[str, Any]) -> dict[str, Any]:
    """Apply structured filters to the product catalog."""
    results = list(PRODUCTS)

    # Category filter (single or list)
    if cats := query.get("categories"):
        if isinstance(cats, str):
            cats = [cats]
        results = [p for p in results if p["category"] in cats]

    # Price range
    if price := query.get("price"):
        if "min" in price:
            results = [p for p in results if p["price"] >= price["min"]]
        if "max" in price:
            results = [p for p in results if p["price"] <= price["max"]]

    # Tags — must match ALL specified tags
    if tags := query.get("tags"):
        results = [p for p in results if all(t in p["tags"] for t in tags)]

    # Rating minimum
    if min_rating := query.get("min_rating"):
        results = [p for p in results if p["rating"] >= min_rating]

    # Stock filter
    if (in_stock := query.get("in_stock")) is not None:
        results = [p for p in results if p["in_stock"] == in_stock]

    # Geo proximity filter (simple bounding box, not Haversine — demo only)
    if geo := query.get("near"):
        lat, lng, radius_deg = geo["lat"], geo["lng"], geo.get("radius_deg", 0.5)
        results = [
            p for p in results
            if abs(p["coords"]["lat"] - lat) <= radius_deg
            and abs(p["coords"]["lng"] - lng) <= radius_deg
        ]

    # Sorting
    if sort := query.get("sort"):
        field = sort.get("field", "price")
        reverse = sort.get("order", "asc") == "desc"
        results = sorted(results, key=lambda p: p.get(field, 0), reverse=reverse)

    # Pagination
    offset = query.get("offset", 0)
    limit = query.get("limit", 10)
    total = len(results)
    results = results[offset : offset + limit]

    return {"total": total, "offset": offset, "limit": limit, "results": results}


# ---------------------------------------------------------------------------
# Simple response-level cache (keyed by method + path + body hash)
# Demonstrates that QUERY responses ARE cacheable per RFC 10008
# ---------------------------------------------------------------------------
_cache: dict[str, tuple[float, Any]] = {}
CACHE_TTL = 30  # seconds


def _cache_key(method: str, path: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body).hexdigest()[:16]
    return f"{method}:{path}:{body_hash}"


def _get_cached(key: str) -> Any | None:
    if key in _cache:
        ts, data = _cache[key]
        if time.time() - ts < CACHE_TTL:
            return data
        del _cache[key]
    return None


def _set_cache(key: str, data: Any) -> None:
    _cache[key] = (time.time(), data)


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

async def search_via_get(request: Request) -> JSONResponse:
    """
    GET /products/search?categories=laptops,phones&price_min=500&price_max=2000&...

    Problem: complex queries become unwieldy URL strings.
    Nested structures (geo, sort) are awkward to encode.
    URL length limits (~2048 chars in practice) cap query complexity.
    """
    params = request.query_params
    query: dict[str, Any] = {}

    if cats := params.get("categories"):
        query["categories"] = cats.split(",")
    if price_min := params.get("price_min"):
        query.setdefault("price", {})["min"] = int(price_min)
    if price_max := params.get("price_max"):
        query.setdefault("price", {})["max"] = int(price_max)
    if tags := params.get("tags"):
        query["tags"] = tags.split(",")
    if min_rating := params.get("min_rating"):
        query["min_rating"] = float(min_rating)
    if in_stock := params.get("in_stock"):
        query["in_stock"] = in_stock.lower() == "true"
    if near_lat := params.get("near_lat"):
        query["near"] = {
            "lat": float(near_lat),
            "lng": float(params.get("near_lng", "0")),
            "radius_deg": float(params.get("near_radius", "0.5")),
        }
    if sort_field := params.get("sort_field"):
        query["sort"] = {"field": sort_field, "order": params.get("sort_order", "asc")}
    if offset := params.get("offset"):
        query["offset"] = int(offset)
    if limit := params.get("limit"):
        query["limit"] = int(limit)

    data = search_products(query)
    return JSONResponse(
        data,
        headers={
            "X-Search-Method": "GET",
            "X-Note": "Query params are flat, nested structures require convention",
        },
    )


async def search_via_post(request: Request) -> JSONResponse:
    """
    POST /products/search  (with JSON body)

    Works, but semantically wrong:
    - POST is NOT safe — intermediaries may assume state mutation
    - POST is NOT idempotent — retries are not guaranteed safe
    - POST responses have limited cacheability (RFC 9110 §9.3.3)
    """
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    if "json" not in content_type:
        return JSONResponse(
            {"error": "Content-Type must be application/json"},
            status_code=415,
            headers={"Accept-Post": "application/json"},
        )

    query = json.loads(body)
    data = search_products(query)
    return JSONResponse(
        data,
        headers={
            "X-Search-Method": "POST",
            "X-Note": "Body is structured but POST is neither safe nor idempotent",
        },
    )


async def search_via_query(request: Request) -> JSONResponse:
    """
    QUERY /products/search  (with JSON body)

    The RFC 10008 way:
    ✓ Safe — no state changes, proxies/caches know this
    ✓ Idempotent — automatic retries are safe
    ✓ Cacheable — cache key includes request body (per RFC 10008 §4)
    ✓ Structured body — no URL encoding gymnastics
    ✓ Accept-Query header — server advertises supported media types
    """
    body = await request.body()

    # RFC 10008 §3: server MUST reject requests without Content-Type
    content_type = request.headers.get("content-type", "")
    if not content_type:
        return JSONResponse(
            {"error": "QUERY requests MUST include a Content-Type header (RFC 10008 §3)"},
            status_code=400,
        )

    # RFC 10008 §3: 415 if media type not supported, with Accept-Query hint
    if "json" not in content_type:
        return JSONResponse(
            {"error": f"Unsupported media type: {content_type}"},
            status_code=415,
            headers={"Accept-Query": '"application/json"'},
        )

    # Check cache — QUERY responses are cacheable (RFC 10008 §4)
    cache_key = _cache_key("QUERY", request.url.path, body)
    if cached := _get_cached(cache_key):
        return JSONResponse(
            cached,
            headers={
                "X-Search-Method": "QUERY",
                "X-Cache": "HIT",
                "X-Cache-Key": cache_key,
                "X-Note": "QUERY responses are cacheable, cache key includes body hash",
            },
        )

    try:
        query = json.loads(body)
    except json.JSONDecodeError as e:
        # RFC 10008 §3: 422 for syntactically valid media type but bad content
        return JSONResponse(
            {"error": f"Unprocessable query content: {e}"},
            status_code=422,
        )

    data = search_products(query)

    # Cache the result
    _set_cache(cache_key, data)

    return JSONResponse(
        data,
        headers={
            "X-Search-Method": "QUERY",
            "X-Cache": "MISS",
            "X-Cache-Key": cache_key,
            "Accept-Query": '"application/json"',
            "X-Note": "Safe + idempotent + cacheable + structured body (RFC 10008)",
        },
    )


async def product_search_options(request: Request) -> JSONResponse:
    """
    OPTIONS /products/search — advertise supported methods and QUERY media types.
    Also used for CORS preflight (QUERY is not CORS-safelisted).
    """
    return JSONResponse(
        {
            "methods": ["GET", "POST", "QUERY"],
            "query_media_types": ["application/json"],
            "query_schema": {
                "categories": "string[] — filter by category (laptops, phones, audio, ...)",
                "price": {"min": "number", "max": "number"},
                "tags": "string[] — must match ALL tags",
                "min_rating": "number (0-5)",
                "in_stock": "boolean",
                "near": {"lat": "number", "lng": "number", "radius_deg": "number"},
                "sort": {"field": "string (price|rating|name)", "order": "asc|desc"},
                "offset": "number (default 0)",
                "limit": "number (default 10)",
            },
        },
        headers={
            "Allow": "GET, POST, QUERY, OPTIONS",
            "Accept-Query": '"application/json"',
            # CORS headers for browser clients
            "Access-Control-Allow-Methods": "GET, POST, QUERY, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Accept",
        },
    )


async def index(request: Request) -> JSONResponse:
    """Landing page with API documentation."""
    return JSONResponse({
        "name": "HTTP QUERY Method Demo (RFC 10008)",
        "description": "Compare GET, POST, and QUERY for the same search operation",
        "endpoints": {
            "GET  /products/search?...": "Search via query string (limited, flat)",
            "POST /products/search":     "Search via JSON body (works, but wrong semantics)",
            "QUERY /products/search":    "Search via JSON body (safe, idempotent, cacheable ✓)",
            "OPTIONS /products/search":  "Discover supported methods and query schema",
        },
        "rfc": "https://datatracker.ietf.org/doc/html/rfc10008",
        "try_it": "See client.sh for curl examples",
    })


# ---------------------------------------------------------------------------
# QUERY method routing — Starlette doesn't natively support QUERY yet,
# so we use a catch-all + manual dispatch.
# ---------------------------------------------------------------------------

async def search_dispatcher(request: Request) -> JSONResponse:
    """Route based on HTTP method, including the non-standard QUERY."""
    match request.method:
        case "GET":
            return await search_via_get(request)
        case "POST":
            return await search_via_post(request)
        case "QUERY":
            return await search_via_query(request)
        case "OPTIONS":
            return await product_search_options(request)
        case _:
            return JSONResponse(
                {"error": f"Method {request.method} not allowed"},
                status_code=405,
                headers={"Allow": "GET, POST, QUERY, OPTIONS"},
            )


# Starlette Route with all methods we want to handle
# We include known methods and rely on the dispatcher for QUERY
routes = [
    Route("/", index),
    Route(
        "/products/search",
        search_dispatcher,
        methods=["GET", "POST", "QUERY", "OPTIONS"],
    ),
]

app = Starlette(routes=routes)
