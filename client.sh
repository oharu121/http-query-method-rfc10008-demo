#!/usr/bin/env bash
# =============================================================================
# HTTP QUERY Method Demo — Client Examples
# =============================================================================
# Start the server first:  uv run uvicorn server:app --reload
#
# These examples show the SAME search done three ways:
#   "Find in-stock laptops or phones, priced $500–$2000, with 'pro' tag,
#    near Tokyo (35.68, 139.76), sorted by price descending"
# =============================================================================

BASE="http://localhost:8000"

echo "=============================================="
echo " 1. GET — Query string (flat, limited)"
echo "=============================================="
echo ""
echo "URL becomes unwieldy with complex filters:"
echo ""

curl -s -D - "$BASE/products/search?\
categories=laptops,phones\
&price_min=500\
&price_max=2000\
&tags=pro\
&min_rating=4.5\
&in_stock=true\
&near_lat=35.68\
&near_lng=139.76\
&near_radius=1.0\
&sort_field=price\
&sort_order=desc" | head -20

echo ""
echo ""
echo "=============================================="
echo " 2. POST — Structured body (wrong semantics)"
echo "=============================================="
echo ""
echo "Body is clean JSON, but POST signals 'state change'."
echo "Caches and proxies treat this as non-cacheable."
echo ""

curl -s -D - -X POST "$BASE/products/search" \
  -H "Content-Type: application/json" \
  -d '{
    "categories": ["laptops", "phones"],
    "price": {"min": 500, "max": 2000},
    "tags": ["pro"],
    "min_rating": 4.5,
    "in_stock": true,
    "near": {"lat": 35.68, "lng": 139.76, "radius_deg": 1.0},
    "sort": {"field": "price", "order": "desc"}
  }' | head -20

echo ""
echo ""
echo "=============================================="
echo " 3. QUERY — The RFC 10008 way"
echo "=============================================="
echo ""
echo "Same structured body, but safe + idempotent + cacheable."
echo ""

curl -s -D - -X QUERY "$BASE/products/search" \
  -H "Content-Type: application/json" \
  -d '{
    "categories": ["laptops", "phones"],
    "price": {"min": 500, "max": 2000},
    "tags": ["pro"],
    "min_rating": 4.5,
    "in_stock": true,
    "near": {"lat": 35.68, "lng": 139.76, "radius_deg": 1.0},
    "sort": {"field": "price", "order": "desc"}
  }' | head -25

echo ""
echo ""
echo "=============================================="
echo " 4. QUERY again — cache HIT"
echo "=============================================="
echo ""
echo "Same query → cached response. Check X-Cache header."
echo ""

curl -s -D - -X QUERY "$BASE/products/search" \
  -H "Content-Type: application/json" \
  -d '{
    "categories": ["laptops", "phones"],
    "price": {"min": 500, "max": 2000},
    "tags": ["pro"],
    "min_rating": 4.5,
    "in_stock": true,
    "near": {"lat": 35.68, "lng": 139.76, "radius_deg": 1.0},
    "sort": {"field": "price", "order": "desc"}
  }' | head -25

echo ""
echo ""
echo "=============================================="
echo " 5. QUERY error cases (RFC 10008 compliance)"
echo "=============================================="
echo ""

echo "--- Missing Content-Type → 400 ---"
curl -s -X QUERY "$BASE/products/search" \
  -d '{"categories": ["laptops"]}' | python3 -m json.tool

echo ""
echo "--- Wrong Content-Type → 415 with Accept-Query ---"
curl -s -D - -X QUERY "$BASE/products/search" \
  -H "Content-Type: text/plain" \
  -d 'find me laptops' | head -10

echo ""
echo "--- Malformed JSON → 422 ---"
curl -s -X QUERY "$BASE/products/search" \
  -H "Content-Type: application/json" \
  -d '{bad json' | python3 -m json.tool

echo ""
echo ""
echo "=============================================="
echo " 6. OPTIONS — Discover QUERY support"
echo "=============================================="
echo ""

curl -s -D - -X OPTIONS "$BASE/products/search" | head -30

echo ""
echo "Done."
