import os
import random
import string
import time
import hashlib
from datetime import datetime, timedelta
from flask import Flask, request, jsonify

app = Flask(__name__)

# Simple in-memory stores
STATE = {
    "ecommerce": {
        "products": [],
        "carts": {},
        "orders": {},
        "idempotency": {},
        "dedupe": {},  # cart_id|payment_method -> order_id
    },
    "booking": {
        "offers": [],
        "reservations": {},
        "idempotency": {},
        "dedupe": {},  # offer_id|traveler_name -> reservation_id
    },
    "delivery": {
        "quotes": {},
        "shipments": {},
        "rate_limits": {},  # token -> {endpoint: [timestamps]}
    },
    "education": {
        "courses": [],
        "enrollments": {},
        "user_completed_courses": {},  # token -> set(course_id)
        "idempotency": {},
    }
}

VALID_TOKENS = {"valid-token", "admin-token"}
ADMIN_TOKENS = {"admin-token"}


def require_auth():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth.split(" ", 1)[1].strip()
    if token not in VALID_TOKENS:
        return None
    return token


def check_rate_limit(token: str, endpoint: str, limit: int = 5, window_seconds: int = 5):
    now = time.time()
    rl = STATE["delivery"]["rate_limits"].setdefault(token, {}).setdefault(endpoint, [])
    # Keep only events within window
    rl[:] = [t for t in rl if now - t <= window_seconds]
    if len(rl) >= limit:
        return False
    rl.append(now)
    return True


def random_id(prefix: str) -> str:
    return prefix + "_" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


def deterministic_id(prefix: str, key: str) -> str:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8].upper()
    return f"{prefix}_{digest}"


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/__test/shutdown")
def test_shutdown():
    shutdown = request.environ.get("werkzeug.server.shutdown")
    if shutdown is not None:
        shutdown()
        return jsonify({"shutdown": True})
    # Fallback hard-exit
    os._exit(0)


# ----- Test utilities (non-prod) -----
@app.post("/__test/reset")
def test_reset():
    payload = request.get_json(force=True, silent=True) or {}
    reset_all = payload.get("all", True)
    if reset_all or payload.get("idempotency"):
        STATE["ecommerce"]["idempotency"].clear()
        STATE["booking"]["idempotency"].clear()
    if reset_all or payload.get("rate_limits"):
        STATE["delivery"]["rate_limits"].clear()
    if payload.get("delivery") or reset_all:
        STATE["delivery"]["quotes"].clear()
        STATE["delivery"]["shipments"].clear()
    if payload.get("ecommerce") or reset_all:
        STATE["ecommerce"]["carts"].clear()
        STATE["ecommerce"]["orders"].clear()
        STATE["ecommerce"]["dedupe"].clear()
    if payload.get("booking") or reset_all:
        STATE["booking"]["reservations"].clear()
        STATE["booking"]["dedupe"].clear()
    if payload.get("education"):
        STATE["education"]["enrollments"].clear()
        STATE["education"]["user_completed_courses"].clear()
    return jsonify({"reset": True})


# ----- Seed data -----

def seed_data():
    # E-commerce products
    if not STATE["ecommerce"]["products"]:
        categories = ["electronics", "fashion", "home", "books"]
        for idx in range(1, 51):
            category = random.choice(categories)
            STATE["ecommerce"]["products"].append({
                "sku": f"SKU-{idx:03d}",
                "name": f"Product {idx}",
                "category": category,
                "price": round(random.uniform(5.0, 500.0), 2),
                "stock": random.randint(0, 100)
            })

    # Booking offers (simplified)
    if not STATE["booking"]["offers"]:
        cities = [("NYC", "SFO"), ("LON", "PAR"), ("DEL", "BLR")]
        for idx in range(1, 21):
            origin, dest = random.choice(cities)
            start = datetime.utcnow() + timedelta(days=random.randint(1, 60))
            end = start + timedelta(days=random.randint(1, 10))
            STATE["booking"]["offers"].append({
                "offer_id": f"OFF-{idx:03d}",
                "origin": origin,
                "destination": dest,
                "price": round(random.uniform(100.0, 1500.0), 2),
                "available_from": start.isoformat() + "Z",
                "available_to": end.isoformat() + "Z"
            })

    # Education courses with prerequisites
    if not STATE["education"]["courses"]:
        STATE["education"]["courses"].extend([
            {"course_id": "intro-ml", "title": "Intro to ML", "level": "beginner", "prerequisites": []},
            {"course_id": "adv-ml", "title": "Advanced ML", "level": "advanced", "prerequisites": ["intro-ml"]},
            {"course_id": "ds-101", "title": "Data Science 101", "level": "beginner", "prerequisites": []},
        ])


# Seed immediately on import
seed_data()

# ----- E-COMMERCE -----
@app.get("/ecommerce/products")
def list_products():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    category = request.args.get("category")
    sort = request.args.get("sort") or "price"
    order = request.args.get("order", "asc")
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 5))
    print(f"[ecommerce.products] args={dict(request.args)}")

    items = STATE["ecommerce"]["products"]
    if category:
        items = [p for p in items if p["category"] == category]

    reverse = order == "desc"
    if sort not in {"price", "name", "stock"}:
        return jsonify({"error": "invalid_sort"}), 400

    items = sorted(items, key=lambda x: x[sort], reverse=reverse)
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    return jsonify({
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items[start:end]
    })


@app.post("/ecommerce/cart")
def create_cart():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(force=True, silent=True) or {}
    items = data.get("items", [])
    if not isinstance(items, list) or not items:
        return jsonify({"error": "invalid_items"}), 400

    for it in items:
        if "sku" not in it or "qty" not in it:
            return jsonify({"error": "invalid_item_format"}), 400

    cart_id = random_id("cart")
    # Price resolution
    sku_to_price = {p["sku"]: p["price"] for p in STATE["ecommerce"]["products"]}
    enriched = []
    total = 0.0
    for it in items:
        price = sku_to_price.get(it["sku"]) or 0.0
        line_total = round(price * int(it["qty"]), 2)
        enriched.append({"sku": it["sku"], "qty": int(it["qty"]), "unit_price": price, "line_total": line_total})
        total += line_total

    STATE["ecommerce"]["carts"][cart_id] = {"cart_id": cart_id, "items": enriched, "total": round(total, 2)}
    return jsonify(STATE["ecommerce"]["carts"][cart_id])


@app.post("/ecommerce/checkout")
def checkout():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(force=True, silent=True) or {}
    cart_id = data.get("cart_id")
    payment_method = data.get("payment_method")
    idem_key = request.headers.get("Idempotency-Key")
    print(f"[ecommerce.checkout] Idempotency-Key={idem_key}")

    if idem_key and idem_key in STATE["ecommerce"]["idempotency"]:
        print("[ecommerce.checkout] returning cached response")
        return jsonify(STATE["ecommerce"]["idempotency"][idem_key])

    if not cart_id or cart_id not in STATE["ecommerce"]["carts"]:
        return jsonify({"error": "invalid_cart"}), 400
    if payment_method not in {"card", "cod"}:
        return jsonify({"error": "invalid_payment_method"}), 422

    # Dedupe without header
    dedupe_key = f"{cart_id}|{payment_method}"
    existing_id = STATE["ecommerce"]["dedupe"].get(dedupe_key)
    if existing_id:
        return jsonify(STATE["ecommerce"]["orders"][existing_id])

    order_id = deterministic_id("order", idem_key) if idem_key else random_id("order")
    print(f"[ecommerce.checkout] generated order_id={order_id}")
    cart = STATE["ecommerce"]["carts"][cart_id]
    order = {
        "order_id": order_id,
        "status": "confirmed",
        "amount": cart["total"],
        "items": cart["items"],
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    STATE["ecommerce"]["orders"][order_id] = order
    STATE["ecommerce"]["dedupe"][dedupe_key] = order_id
    if idem_key:
        STATE["ecommerce"]["idempotency"][idem_key] = order
    return jsonify(order)


@app.get("/ecommerce/orders/<order_id>")
def get_order(order_id):
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401
    order = STATE["ecommerce"]["orders"].get(order_id)
    if not order:
        return jsonify({"error": "not_found"}), 404
    return jsonify(order)


# ----- BOOKING -----
@app.post("/booking/search")
def booking_search():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(force=True, silent=True) or {}
    origin = payload.get("origin")
    destination = payload.get("destination")
    start = payload.get("start_date")
    end = payload.get("end_date")

    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00")) if start else None
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00")) if end else None
    except Exception:
        return jsonify({"error": "invalid_date"}), 400

    if not origin or not destination or not start_dt or not end_dt or end_dt <= start_dt:
        return jsonify({"error": "invalid_search"}), 400

    offers = [o for o in STATE["booking"]["offers"] if o["origin"] == origin and o["destination"] == destination]
    # Filter by availability window
    def within(o):
        of = datetime.fromisoformat(o["available_from"].replace("Z", "+00:00"))
        ot = datetime.fromisoformat(o["available_to"].replace("Z", "+00:00"))
        return start_dt >= of and end_dt <= ot

    offers = [o for o in offers if within(o)]
    # Sort by price asc
    offers.sort(key=lambda x: x["price"])
    return jsonify({"total": len(offers), "items": offers})


@app.post("/booking/reservations")
def create_reservation():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(force=True, silent=True) or {}
    offer_id = payload.get("offer_id")
    traveler = payload.get("traveler") or {}
    idem_key = request.headers.get("Idempotency-Key")
    print(f"[booking.reservations] Idempotency-Key={idem_key}")

    if idem_key and idem_key in STATE["booking"]["idempotency"]:
        print("[booking.reservations] returning cached response")
        return jsonify(STATE["booking"]["idempotency"][idem_key])

    if not offer_id or not any(o["offer_id"] == offer_id for o in STATE["booking"]["offers"]):
        return jsonify({"error": "invalid_offer"}), 404
    if not traveler.get("name"):
        return jsonify({"error": "invalid_traveler"}), 422

    # Dedupe without header
    dedupe_key = f"{offer_id}|{traveler.get('name','')}"
    existing_id = STATE["booking"]["dedupe"].get(dedupe_key)
    if existing_id:
        return jsonify(STATE["booking"]["reservations"][existing_id])

    res_id = deterministic_id("res", idem_key) if idem_key else random_id("res")
    print(f"[booking.reservations] generated reservation_id={res_id}")
    reservation = {
        "reservation_id": res_id,
        "offer_id": offer_id,
        "traveler": traveler,
        "status": "confirmed",
        "cancellation_policy": {"refund_percent": 80, "deadline_hours": 48},
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    STATE["booking"]["reservations"][res_id] = reservation
    STATE["booking"]["dedupe"][dedupe_key] = res_id
    if idem_key:
        STATE["booking"]["idempotency"][idem_key] = reservation
    return jsonify(reservation)


@app.post("/booking/reservations/<res_id>/cancel")
def cancel_reservation(res_id):
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    res = STATE["booking"]["reservations"].get(res_id)
    if not res:
        if res_id in STATE["booking"]["reservations"]:
            res = STATE["booking"]["reservations"][res_id]
        else:
            return jsonify({"error": "not_found"}), 404

    refund = 0
    policy = res.get("cancellation_policy", {"refund_percent": 0, "deadline_hours": 0})
    try:
        now = datetime.utcnow()
        created_raw = res.get("created_at")
        if created_raw:
            created = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
            hours = (now - created).total_seconds() / 3600.0
            refund = policy.get("refund_percent", 0) if hours <= policy.get("deadline_hours", 0) else 0
    except Exception:
        refund = policy.get("refund_percent", 0)

    res["status"] = "canceled"
    res["refund_percent"] = refund
    return jsonify(res)


# ----- DELIVERY -----
@app.post("/delivery/quotes")
def get_quote():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    if not check_rate_limit(token, "quotes", limit=5, window_seconds=3):
        return jsonify({"error": "rate_limited"}), 429

    payload = request.get_json(force=True, silent=True) or {}
    weight = payload.get("weight_kg")
    distance = payload.get("distance_km")
    sla = payload.get("sla", "standard")

    if not isinstance(weight, (int, float)) or weight <= 0:
        return jsonify({"error": "invalid_weight"}), 422
    if not isinstance(distance, (int, float)) or distance <= 0:
        return jsonify({"error": "invalid_distance"}), 422

    base = 5.0 + 0.5 * weight + 0.3 * distance
    multiplier = 1.0 if sla == "standard" else 1.5 if sla == "express" else 2.0 if sla == "same_day" else None
    if multiplier is None:
        return jsonify({"error": "invalid_sla"}), 400

    price = round(base * multiplier, 2)
    quote_id = random_id("qte")
    quote = {"quote_id": quote_id, "price": price, "currency": "USD", "sla": sla}
    STATE["delivery"]["quotes"][quote_id] = quote
    return jsonify(quote)


@app.post("/delivery/shipments")
def create_shipment():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(force=True, silent=True) or {}
    quote_id = payload.get("quote_id")
    address = payload.get("address") or {}
    if quote_id not in STATE["delivery"]["quotes"]:
        return jsonify({"error": "invalid_quote"}), 404
    if not address.get("line1") or not address.get("zip"):
        return jsonify({"error": "invalid_address"}), 422

    shipment_id = random_id("shp")
    tracking = random_id("TRK")
    shipment = {
        "shipment_id": shipment_id,
        "tracking_number": tracking,
        "status": "label_created",
        "events": [
            {"ts": datetime.utcnow().isoformat() + "Z", "status": "label_created"}
        ]
    }
    STATE["delivery"]["shipments"][shipment_id] = shipment
    return jsonify(shipment)


@app.get("/delivery/shipments/<shipment_id>/tracking")
def get_tracking(shipment_id):
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401
    shp = STATE["delivery"]["shipments"].get(shipment_id)
    if not shp:
        return jsonify({"error": "not_found"}), 404
    # Simulate state progression
    statuses = ["in_transit", "out_for_delivery", "delivered"]
    if shp["status"] != "delivered":
        next_status = statuses[min(statuses.index(shp["status"]) + 1 if shp["status"] in statuses else 0, len(statuses)-1)] if shp["status"] in statuses else statuses[0]
        if shp["status"] != next_status:
            shp["status"] = next_status
            shp["events"].append({"ts": datetime.utcnow().isoformat() + "Z", "status": next_status})
    return jsonify(shp)


# ----- EDUCATION -----
@app.get("/education/courses")
def list_courses():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    level = request.args.get("level")
    items = STATE["education"]["courses"]
    if level:
        items = [c for c in items if c["level"] == level]
    return jsonify({"total": len(items), "items": items})


@app.post("/education/enrollments")
def create_enrollment():
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(force=True, silent=True) or {}
    course_id = payload.get("course_id")
    student = payload.get("student") or {}

    course = next((c for c in STATE["education"]["courses"] if c["course_id"] == course_id), None)
    if not course:
        return jsonify({"error": "invalid_course"}), 404
    if not student.get("name"):
        return jsonify({"error": "invalid_student"}), 422

    completed = STATE["education"]["user_completed_courses"].setdefault(token, set())
    missing = [cid for cid in course.get("prerequisites", []) if cid not in completed]
    if missing:
        return jsonify({"error": "prerequisites_missing", "missing": missing}), 409

    enr_id = random_id("enr")
    enrollment = {
        "enrollment_id": enr_id,
        "course_id": course_id,
        "student": student,
        "status": "enrolled",
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    STATE["education"]["enrollments"][enr_id] = enrollment
    return jsonify(enrollment)


@app.get("/education/enrollments/<enr_id>")
def get_enrollment(enr_id):
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401
    enr = STATE["education"]["enrollments"].get(enr_id)
    if not enr:
        return jsonify({"error": "not_found"}), 404
    return jsonify(enr)


@app.post("/education/enrollments/<enr_id>/complete")
def complete_enrollment(enr_id):
    token = require_auth()
    if not token:
        return jsonify({"error": "unauthorized"}), 401
    enr = STATE["education"]["enrollments"].get(enr_id)
    if not enr:
        return jsonify({"error": "not_found"}), 404
    enr["status"] = "completed"
    # Mark course as completed for the user (token acts as user)
    completed = STATE["education"]["user_completed_courses"].setdefault(token, set())
    completed.add(enr["course_id"])
    return jsonify(enr)


if __name__ == "__main__":
    port = int(os.getenv("MOCK_PORT", "5001"))
    app.run(host="127.0.0.1", port=port, debug=False)