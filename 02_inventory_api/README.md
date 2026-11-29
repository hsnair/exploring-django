# Product Inventory API

## Problem Statement

You are given an existing Django + Django REST Framework (DRF) backend for a **Product Inventory** service backed by SQLite and Django's in-memory cache (`LocMemCache`). Several endpoints have defects that cause part of the automated test suite to fail.

Your task is to inspect the codebase, identify and fix all issues so that the API adheres to the specification below, and make all 10 automated tests pass without modifying `inventory/tests.py`.

---

## Data Model

### `Product`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | AutoField | Primary key (read-only) |
| `sku` | CharField(50) | Unique stock keeping unit |
| `name` | CharField(200) | Product name |
| `category` | CharField(100) | Product category (indexed) |
| `price` | DecimalField(10, 2) | Unit price (must be `>= 0`) |
| `stock` | PositiveIntegerField | Available inventory count (default `0`) |
| `is_active` | BooleanField | Whether the product is active (default `True`) |
| `created_at` | DateTimeField | Creation timestamp (read-only) |
| `updated_at` | DateTimeField | Last updated timestamp (read-only) |

---

## API Endpoint Specifications

All endpoints are served under `/api/`.

### 1. List Products
- **Endpoint:** `GET /api/products/`
- **Success Response:** `200 OK`
- **Response Body:** Paginated JSON envelope:
  ```json
  {
    "count": 12,
    "page": 2,
    "page_size": 5,
    "total_pages": 3,
    "results": [
      {
        "id": 6,
        "sku": "BOOK-002",
        "name": "Two Scoops of Django",
        "category": "books",
        "price": "55.00",
        "stock": 60,
        "is_active": true,
        "created_at": "2026-11-29T08:00:00Z",
        "updated_at": "2026-11-29T08:00:00Z"
      }
    ]
  }
  ```

#### Query Parameters
1. **Filtering (all filters may be combined freely):**
   - `category` — Case-insensitive exact match on `category`.
   - `min_price` — Minimum inclusive `price` (`price >= min_price`). Must return `400 Bad Request` if the value is not a valid decimal number.
   - `max_price` — Maximum inclusive `price` (`price <= max_price`). Must return `400 Bad Request` if the value is not a valid decimal number.
2. **Sorting:**
   - `sort` — Allowed fields: `id`, `name`, `category`, `price`, `stock`, `created_at`.
   - Prefix with `-` for descending order (e.g., `?sort=-price`).
   - Defaults to ascending `id`.
   - Must return `400 Bad Request` if an unsupported field is provided.
3. **Manual Pagination:**
   - `page` — 1-based page number (default `1`). Must return `400 Bad Request` if not an integer or `< 1`.
   - `page_size` — Number of items per page (default `10`, maximum `100`). Must return `400 Bad Request` if not an integer, `< 1`, or `> 100`.
   - Each page `p` of size `s` must return the exact slice `[(p - 1) * s : p * s]`.
   - `total_pages` is `ceil(count / page_size)` when `count > 0`, or `0` when `count == 0`.
4. **Caching (`LocMemCache`):**
   - List responses are cached in Django's default cache (`LocMemCache`).
   - Distinct combinations of query parameters (filters, sorting, and pagination) must never collide on the same cache entry.
   - Any write operation (`POST /api/products/` or `PATCH /api/products/<id>/`) must invalidate stale cached product list responses so subsequent `GET /api/products/` requests immediately return up-to-date data.

### 2. Create Product
- **Endpoint:** `POST /api/products/`
- **Request Body:**
  ```json
  {
    "sku": "ELEC-099",
    "name": "Noise-Canceling Headphones",
    "category": "electronics",
    "price": "199.99",
    "stock": 20
  }
  ```
- **Success Response:** `201 Created` with the created product JSON.
- **Error Response:** `400 Bad Request` on invalid input (e.g., duplicate SKU or negative price).

### 3. Retrieve Product Details
- **Endpoint:** `GET /api/products/<id>/`
- **Success Response:** `200 OK` with the product JSON.
- **Error Response:** `404 Not Found` if no product exists with the given `id`.

### 4. Update Product (Partial)
- **Endpoint:** `PATCH /api/products/<id>/`
- **Request Body:** Any subset of writable `Product` fields (e.g., `{"price": "19.99", "stock": 42}`).
- **Success Response:** `200 OK` with the updated product JSON.
- **Error Responses:** `400 Bad Request` on invalid input; `404 Not Found` if the product does not exist.

---

## Setup & Running Tests

From inside `02_inventory_api/`:

```bash
# Run migrations
python manage.py migrate

# Run the test suite
python manage.py test
```

> If using the repository virtual environment from `02_inventory_api/`:
> - Windows (PowerShell): `..\.venv\Scripts\python.exe manage.py test`
> - macOS / Linux: `../.venv/bin/python manage.py test`
