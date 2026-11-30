"""
HK-Link Logistics Management System (LMS) - Flask API

Layering: routes in this module, persistence in db.py, domain rules in
services.py, access control in security.py.
"""

import os

from flask import Flask, jsonify, render_template, request, send_file, session
from werkzeug.security import check_password_hash

import db
from db import (
    build_shipment_dict,
    build_shipment_dicts,
    generate_next_tracking_id,
    get_db,
    init_db,
    now_str,
)
from security import require_roles
from services import LIFECYCLE_STAGES, get_transition_metadata, mask_phone

app = Flask(__name__)
# Secret key for signing HttpOnly session cookies (in production, load from environment variable)
app.secret_key = os.environ.get("LMS_SECRET_KEY", "hk-link-lms-comp3500sef-2026-secret")


# Strict 5-stage parcel lifecycle (FR-05 & NFR-02)
LIFECYCLE_STAGES = [
    "Order Created",
    "Picked Up",
    "Sorting Hub (Kwai Chung)",
    "Out for Delivery",
    "Delivered",
]

# =====================================================================
# PRESENTATION ROUTE
# =====================================================================
@app.route("/")
def index():
    return render_template("index.html")


# =====================================================================
# AUTHENTICATION API (LOGIN / LOGOUT / SESSION CHECK)
# =====================================================================
@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    conn = get_db()
    user_row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if not user_row or not check_password_hash(user_row["password_hash"], password):
        return jsonify({"error": "Invalid username or password. Access denied."}), 401

    user_payload = {
        "id": user_row["id"],
        "username": user_row["username"],
        "role": user_row["role"],
        "displayName": user_row["displayName"],
        "driverId": user_row["driverId"] or "",
    }
    session["user"] = user_payload
    return jsonify({"message": "Login successful", "user": user_payload}), 200


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.pop("user", None)
    return jsonify({"message": "Logged out successfully"}), 200


@app.route("/api/auth/me", methods=["GET"])
def api_me():
    user = session.get("user")
    return jsonify({"authenticated": bool(user), "user": user}), 200


# =====================================================================
# PUBLIC CUSTOMER TRACKING API (NO LOGIN REQUIRED - FR-07 & FR-08)
# =====================================================================
@app.route("/api/public/demo-ids", methods=["GET"])
def api_public_demo_ids():
    conn = get_db()
    rows = conn.execute("SELECT id, status FROM shipments ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify({"items": [dict(r) for r in rows]}), 200


@app.route("/api/public/track/<tracking_id>", methods=["GET"])
def api_public_track(tracking_id):
    tid = tracking_id.strip().upper()
    conn = get_db()
    row = conn.execute("SELECT * FROM shipments WHERE UPPER(id) = ?", (tid,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": f"Shipment Not Found ({tracking_id})", "code": 404}), 404

    order = build_shipment_dict(conn, row)
    # NFR-04: the public endpoint must not disclose full contact details
    order["receiverPhone"] = mask_phone(order.get("receiverPhone"))
    driver_info = None
    if order["driverId"]:
        drv = conn.execute(
            "SELECT id, name, truckId, routeZone, phone FROM drivers WHERE id = ?",
            (order["driverId"],),
        ).fetchone()
        if drv:
            driver_info = dict(drv)
            driver_info["phone"] = mask_phone(driver_info.get("phone"))
    conn.close()
    return jsonify({"shipment": order, "driver": driver_info}), 200


# =====================================================================
# PROTECTED OPERATIONS API (ADMIN & DRIVER PORTALS)
# =====================================================================
@app.route("/api/drivers", methods=["GET"])
@require_roles("admin", "driver")
def api_get_drivers():
    conn = get_db()
    rows = conn.execute("SELECT * FROM drivers ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify({"drivers": [dict(r) for r in rows]}), 200


@app.route("/api/shipments", methods=["GET"])
@require_roles("admin", "driver")
def api_get_shipments():
    user = session["user"]
    conn = get_db()
    if user["role"] == "driver":
        rows = conn.execute(
            "SELECT * FROM shipments WHERE driverId = ? ORDER BY id ASC",
            (user["driverId"],),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM shipments ORDER BY id ASC").fetchall()

    shipments = build_shipment_dicts(conn, rows)
    next_id = generate_next_tracking_id(conn)
    conn.close()
    return jsonify({"shipments": shipments, "nextTrackingId": next_id}), 200


@app.route("/api/shipments", methods=["POST"])
@require_roles("admin")
def api_create_shipment():
    data = request.get_json(silent=True) or {}
    sender = (data.get("senderName") or "").strip()
    origin = (data.get("originDistrict") or "").strip()
    receiver = (data.get("receiverName") or "").strip()
    phone = (data.get("receiverPhone") or "").strip()
    dest = (data.get("destAddress") or "").strip()
    priority = data.get("priority") or "Standard"
    package_desc = (data.get("packageDesc") or "").strip() or "Standard Commercial Parcel"
    driver_id = (data.get("driverId") or "").strip() or None

    errors = []
    if not sender:
        errors.append("Sender Name / Company is required.")
    if not receiver:
        errors.append("Receiver Full Name is required.")
    if not phone:
        errors.append("Receiver Contact Phone is required.")
    if not dest:
        errors.append("Full Destination Address in Hong Kong is required.")
    try:
        weight = float(data.get("weightKg"))
        if weight < 0.1 or weight > 500:
            errors.append("Parcel Weight must be a valid positive number between 0.1 kg and 500 kg.")
    except (TypeError, ValueError):
        errors.append("Parcel Weight must be a valid positive number between 0.1 kg and 500 kg.")

    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    conn = get_db()
    tracking_id = generate_next_tracking_id(conn)
    ts = now_str()
    est = "Same-Day HK (By 19:00)" if priority == "Express" else "Next-Day HK (By 18:00)"

    drv_note = " Awaiting fleet dispatch."
    if driver_id:
        drv = conn.execute("SELECT name, truckId FROM drivers WHERE id = ?", (driver_id,)).fetchone()
        if drv:
            drv_note = f" Pre-assigned to {drv['name']} ({drv['truckId']})."

    init_note = f"Shipment registered via Admin Portal.{drv_note}"

    conn.execute(
        "INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tracking_id, sender, origin, receiver, phone, dest, weight, priority, package_desc, "Order Created", driver_id, ts, est),
    )
    conn.execute(
        "INSERT INTO tracking_history (shipmentId, stage, timestamp, location, note) VALUES (?, ?, ?, ?, ?)",
        (tracking_id, "Order Created", ts, origin, init_note),
    )
    conn.commit()
    created = build_shipment_dict(conn, conn.execute("SELECT * FROM shipments WHERE id = ?", (tracking_id,)).fetchone())
    conn.close()
    return jsonify({"message": f"Created shipment {tracking_id}", "shipment": created}), 201


@app.route("/api/shipments/<order_id>", methods=["PUT"])
@require_roles("admin")
def api_update_shipment(order_id):
    data = request.get_json(silent=True) or {}
    sender = (data.get("senderName") or "").strip()
    origin = (data.get("originDistrict") or "").strip()
    receiver = (data.get("receiverName") or "").strip()
    phone = (data.get("receiverPhone") or "").strip()
    dest = (data.get("destAddress") or "").strip()
    priority = data.get("priority") or "Standard"
    package_desc = (data.get("packageDesc") or "").strip() or "Standard Commercial Parcel"
    driver_id = (data.get("driverId") or "").strip() or None

    errors = []
    if not sender:
        errors.append("Sender Name / Company is required.")
    if not receiver:
        errors.append("Receiver Full Name is required.")
    if not phone:
        errors.append("Receiver Contact Phone is required.")
    if not dest:
        errors.append("Full Destination Address in Hong Kong is required.")
    try:
        weight = float(data.get("weightKg"))
        if weight < 0.1 or weight > 500:
            errors.append("Parcel Weight must be a valid positive number between 0.1 kg and 500 kg.")
    except (TypeError, ValueError):
        errors.append("Parcel Weight must be a valid positive number between 0.1 kg and 500 kg.")

    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    conn = get_db()
    existing = conn.execute("SELECT id, status FROM shipments WHERE id = ?", (order_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Shipment not found"}), 404
    if existing["status"] == "Delivered":
        conn.close()
        return jsonify({"error": "Record locked: shipment already delivered (ePOD archived)."}), 409

    conn.execute(
        """
        UPDATE shipments
        SET senderName = ?, originDistrict = ?, receiverName = ?, receiverPhone = ?,
            destAddress = ?, weightKg = ?, priority = ?, packageDesc = ?, driverId = ?
        WHERE id = ?
        """,
        (sender, origin, receiver, phone, dest, weight, priority, package_desc, driver_id, order_id),
    )
    conn.commit()
    updated = build_shipment_dict(conn, conn.execute("SELECT * FROM shipments WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    return jsonify({"message": f"Updated shipment {order_id}", "shipment": updated}), 200


@app.route("/api/shipments/<order_id>", methods=["DELETE"])
@require_roles("admin")
def api_delete_shipment(order_id):
    conn = get_db()
    existing = conn.execute("SELECT id, status FROM shipments WHERE id = ?", (order_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Shipment not found"}), 404
    if existing["status"] == "Delivered":
        conn.close()
        return jsonify({"error": "Record locked: shipment already delivered (ePOD archived)."}), 409

    conn.execute("DELETE FROM shipments WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Deleted shipment {order_id}"}), 200


@app.route("/api/shipments/<order_id>/assign", methods=["PATCH"])
@require_roles("admin")
def api_assign_driver(order_id):
    data = request.get_json(silent=True) or {}
    driver_id = (data.get("driverId") or "").strip() or None

    conn = get_db()
    order = conn.execute("SELECT * FROM shipments WHERE id = ?", (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify({"error": "Shipment not found"}), 404

    drv = None
    if driver_id:
        drv = conn.execute("SELECT * FROM drivers WHERE id = ?", (driver_id,)).fetchone()
        if not drv:
            conn.close()
            return jsonify({"error": "Driver not found"}), 404
        if float(order["weightKg"]) > float(drv["maxCapacityKg"]):
            conn.close()
            return (
                jsonify(
                    {
                        "error": (
                            f"Assignment rejected: {order['weightKg']} kg exceeds "
                            f"{drv['name']}'s vehicle capacity of {drv['maxCapacityKg']} kg."
                        )
                    }
                ),
                400,
            )

    conn.execute("UPDATE shipments SET driverId = ? WHERE id = ?", (driver_id, order_id))
    if drv:
        conn.execute(
            "INSERT INTO tracking_history (shipmentId, stage, timestamp, location, note) VALUES (?, ?, ?, ?, ?)",
            (order_id, order["status"], now_str(), "Kwai Chung Central Dispatch Desk", f"Assigned to courier {drv['name']} (Vehicle: {drv['truckId']})."),
        )
    conn.commit()
    updated = build_shipment_dict(conn, conn.execute("SELECT * FROM shipments WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    msg = f"Assigned {drv['name']} to {order_id}" if drv else f"Unassigned driver from {order_id}"
    return jsonify({"message": msg, "shipment": updated}), 200


@app.route("/api/shipments/<order_id>/advance", methods=["POST"])
@require_roles("admin", "driver")
def api_advance_stage(order_id):
    user = session["user"]
    conn = get_db()
    row = conn.execute("SELECT * FROM shipments WHERE id = ?", (order_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Shipment not found"}), 404

    order = dict(row)
    # Drivers can only advance parcels assigned to them
    if user["role"] == "driver" and order["driverId"] != user["driverId"]:
        conn.close()
        return jsonify({"error": "Forbidden: This parcel is not assigned to your account."}), 403

    try:
        current_idx = LIFECYCLE_STAGES.index(order["status"])
    except ValueError:
        conn.close()
        return jsonify({"error": "Invalid current shipment status."}), 400

    if current_idx >= len(LIFECYCLE_STAGES) - 1:
        conn.close()
        return jsonify({"error": 'Shipment has already reached the final "Delivered" state.'}), 400

    # NFR-02 / TC-02 Business Rule: Must assign a driver before advancing past "Order Created"
    if current_idx == 0 and not order["driverId"]:
        conn.close()
        return jsonify({"error": 'Business Rule Violation: Assign a Driver / Truck before advancing from "Order Created" to "Picked Up".'}), 400

    next_stage = LIFECYCLE_STAGES[current_idx + 1]
    loc, note = get_transition_metadata(conn, order, next_stage)
    ts = now_str()

    conn.execute("UPDATE shipments SET status = ? WHERE id = ?", (next_stage, order_id))
    conn.execute(
        "INSERT INTO tracking_history (shipmentId, stage, timestamp, location, note) VALUES (?, ?, ?, ?, ?)",
        (order_id, next_stage, ts, loc, note),
    )
    conn.commit()
    updated = build_shipment_dict(conn, conn.execute("SELECT * FROM shipments WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    return jsonify({"message": f'{order_id} transitioned to "{next_stage}"', "shipment": updated}), 200


# =====================================================================
# DATABASE EXPORT & RESET UTILITIES (ADMIN ONLY)
# =====================================================================
@app.route("/api/db/export", methods=["GET"])
@require_roles("admin")
def api_export_db():
    return send_file(db.DB_PATH, as_attachment=True, download_name="hk_link_lms_database.sqlite")


@app.route("/api/db/reset", methods=["POST"])
@require_roles("admin")
def api_reset_db():
    init_db(force_reset=True)
    return jsonify({"message": "SQLite database reset and re-seeded with default Hong Kong data!"}), 200


if __name__ == "__main__":
    init_db()
    print("=" * 65)
    print("  HK-Link Logistics Management System (LMS) v4.0 — Flask Server")
    print("  Open in browser: http://127.0.0.1:5000")
    print("  Admin Login:  admin / admin123")
    print("  Driver Login: driver_hui / driver123  (Hui Ka Hing 許家興)")
    print("=" * 65)
    app.run(host="127.0.0.1", port=5000, debug=os.environ.get("LMS_DEBUG") == "1")
