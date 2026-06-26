# HTTP QUERY Method Demo (RFC 10008)

HTTP QUERY = safe + idempotent + cacheable + request body.

Same product search API served via GET, POST, and QUERY to compare behavior.

## Quick Start

```bash
uv sync
uv run uvicorn server:app --reload
```

## Try It

### curl

```bash
# QUERY (RFC 10008)
curl -s -X QUERY http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{"categories": ["laptops"], "price": {"min": 500, "max": 2000}, "in_stock": true}'

# GET (same query, flat params)
curl -s "http://localhost:8000/products/search?categories=laptops&price_min=500&price_max=2000&in_stock=true"

# POST (same query, wrong semantics)
curl -s -X POST http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{"categories": ["laptops"], "price": {"min": 500, "max": 2000}, "in_stock": true}'
```

### Python client

```bash
uv run python client.py
```

### Shell script (full comparison)

```bash
bash client.sh
```

## Files

| File | Description |
|------|-------------|
| `server.py` | Starlette server with GET/POST/QUERY handlers, caching, RFC 10008 error handling |
| `client.py` | Python httpx client — runs all 3 methods and prints comparison |
| `client.sh` | curl examples with response headers visible |

## Query Schema

```json
{
  "categories": ["laptops", "phones"],
  "price": {"min": 500, "max": 2000},
  "tags": ["pro"],
  "min_rating": 4.5,
  "in_stock": true,
  "near": {"lat": 35.68, "lng": 139.76, "radius_deg": 1.0},
  "sort": {"field": "price", "order": "desc"},
  "offset": 0,
  "limit": 10
}
```

All fields optional. `OPTIONS /products/search` returns the full schema.

## What to Observe

| Header | Meaning |
|--------|---------|
| `X-Cache: HIT/MISS` | QUERY responses are cached (keyed by body hash) |
| `Accept-Query` | Server advertises supported query media types |
| `X-Search-Method` | Which handler processed the request |

## RFC 10008 Error Handling

| Scenario | Status | RFC Reference |
|----------|--------|---------------|
| No `Content-Type` | 400 | Section 3 |
| Unsupported media type | 415 + `Accept-Query` header | Section 3 |
| Malformed body | 422 | Section 3 |

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
