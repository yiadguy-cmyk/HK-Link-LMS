"""Latency benchmark for NFR-01.

Creates a throw-away database, seeds N shipments (each with one tracking row) and
measures the two read endpoints most used by the UI:

    GET /api/shipments            (admin dashboard / order table)
    GET /api/public/track/<id>    (customer portal)

Usage:
    python scripts/benchmark.py [shipments] [requests]

The numbers are wall-clock latencies through Flask's test client, i.e. they exclude
network time but include routing, queries and JSON serialisation.
"""

import os
import statistics
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import db as app_db  # noqa: E402
import app as app_module  # noqa: E402

SHIPMENTS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
REQUESTS = int(sys.argv[2]) if len(sys.argv) > 2 else 200

STATUSES = [
    "Order Created",
    "Picked Up",
    "Sorting Hub (Kwai Chung)",
    "Out for Delivery",
    "Delivered",
]
DRIVERS = ["DRV-101", "DRV-204", "DRV-308", "DRV-402", ""]


def percentile(values, pct):
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round(pct / 100 * len(ordered))) - 1))
    return ordered[index]


def main():
    handle, path = tempfile.mkstemp(prefix="lms-bench-", suffix=".db")
    os.close(handle)
    app_db.DB_PATH = path
    app_db.init_db(force_reset=True)

    conn = app_db.get_db()
    cur = conn.cursor()
    for i in range(7, SHIPMENTS + 1):
        shipment_id = f"LMS-2026-{i:05d}"
        status = STATUSES[i % len(STATUSES)]
        cur.execute(
            "INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                shipment_id,
                f"Sender {i}",
                "Sha Tin",
                f"Receiver {i}",
                "+852 9000 0000",
                "1 Benchmark Road",
                10.0,
                "Standard",
                "Benchmark parcel",
                status,
                DRIVERS[i % len(DRIVERS)] or None,
                "2026-11-30 00:00",
                "2026-12-01 00:00",
            ),
        )
        cur.execute(
            "INSERT INTO tracking_history (shipmentId, stage, timestamp, location, note)"
            " VALUES (?, ?, ?, ?, ?)",
            (shipment_id, status, "2026-11-30 00:00", "Benchmark Hub", "seed"),
        )
    conn.commit()
    conn.close()

    app_module.app.config.update(TESTING=True)
    client = app_module.app.test_client()
    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})

    def time_calls(path_fn):
        samples = []
        for _ in range(REQUESTS):
            start = time.perf_counter()
            response = client.get(path_fn())
            response.get_json()
            samples.append((time.perf_counter() - start) * 1000)
        return samples

    list_samples = time_calls(lambda: "/api/shipments")
    track_samples = time_calls(lambda: "/api/public/track/LMS-2026-00001")

    print(f"shipments: {SHIPMENTS}  requests per endpoint: {REQUESTS}")
    for label, samples in (("GET /api/shipments", list_samples),
                           ("GET /api/public/track", track_samples)):
        print(
            "{0:24s} p50 {1:7.1f} ms   p95 {2:7.1f} ms   max {3:7.1f} ms".format(
                label,
                statistics.median(samples),
                percentile(samples, 95),
                max(samples),
            )
        )

    os.remove(path)


if __name__ == "__main__":
    main()
