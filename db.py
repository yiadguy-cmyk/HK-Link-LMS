"""SQLite persistence layer: connection handling, schema and row helpers."""

import os
import sqlite3
from datetime import datetime

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "hk_link_lms.db")


# Pre-configured Hong Kong Fleet & Drivers (Updated DRV-308 to Hui Ka Hing)
HK_DRIVERS = [
    {
        "id": "DRV-101",
        "name": "Chan Tai Man (陳大文)",
        "truckId": "TRK-HK-101",
        "routeZone": "Kowloon & Ho Man Tin",
        "phone": "+852 9188 2041",
        "maxCapacityKg": 120.0,
    },
    {
        "id": "DRV-204",
        "name": "Wong Ka Wai (黃家偉)",
        "truckId": "TRK-KLN-204",
        "routeZone": "Hong Kong Island (Central / Wan Chai)",
        "phone": "+852 9302 7719",
        "maxCapacityKg": 100.0,
    },
    {
        "id": "DRV-308",
        "name": "Hui Ka Hing (許家興)",
        "truckId": "TRK-NT-308",
        "routeZone": "New Territories (Sha Tin / Tsuen Wan)",
        "phone": "+852 6421 8803",
        "maxCapacityKg": 150.0,
    },
    {
        "id": "DRV-402",
        "name": "Ho Wan Sze (何韻詩)",
        "truckId": "TRK-EXP-402",
        "routeZone": "Cross-Harbour Express Priority",
        "phone": "+852 9811 5530",
        "maxCapacityKg": 80.0,
    },
]

# Pre-seeded Role-Based Accounts (Passwords hashed via Werkzeug before DB insert)
INITIAL_USERS = [
    ("admin", "admin123", "admin", "Logistics Manager (Admin)", None),
    ("driver_hui", "driver123", "driver", "Hui Ka Hing (許家興)", "DRV-308"),
    ("driver_chan", "driver123", "driver", "Chan Tai Man (陳大文)", "DRV-101"),
    ("driver_wong", "driver123", "driver", "Wong Ka Wai (黃家偉)", "DRV-204"),
    ("driver_ho", "driver123", "driver", "Ho Wan Sze (何韻詩)", "DRV-402"),
]

INITIAL_ORDERS = [
    {
        "id": "LMS-2026-001",
        "senderName": "Pacific Semiconductor HK Ltd",
        "originDistrict": "Sha Tin Science Park",
        "receiverName": "Prof. Kenneth Wong (MU Computing Lab)",
        "receiverPhone": "+852 2768 6800",
        "destAddress": "Block C, 30 Good Shepherd Street, Ho Man Tin, Kowloon",
        "weightKg": 14.5,
        "priority": "Express",
        "packageDesc": "AI Edge Server Blades (Fragile)",
        "status": "Out for Delivery",
        "driverId": "DRV-101",
        "createdAt": "2026-10-21 09:15",
        "estimatedDelivery": "2026-10-22 17:30",
        "history": [
            ("Order Created", "2026-10-21 09:15", "Sha Tin Science Park (Online Booking)", "Shipment order registered and barcode label generated."),
            ("Picked Up", "2026-10-21 11:40", "Sha Tin Science Park Phase 2", "Collected by courier Chan Tai Man (TRK-HK-101)."),
            ("Sorting Hub (Kwai Chung)", "2026-10-21 16:05", "Kwai Chung Logistics Hub (Terminal 4)", "Scanned through automated optical sorting line; routed to Kowloon Bay/Ho Man Tin cage."),
            ("Out for Delivery", "2026-10-22 09:30", "Ho Man Tin / Princess Margaret Rd Corridor", "Out for final delivery with driver Chan Tai Man (+852 9188 2041)."),
        ],
    },
    {
        "id": "LMS-2026-002",
        "senderName": "Harbour Luxury Watch Group",
        "originDistrict": "Tsim Sha Tsui Commercial Hub",
        "receiverName": "Ms. Vivian Chow",
        "receiverPhone": "+852 9088 1122",
        "destAddress": "Suite 3208, Two International Finance Centre (IFC), Central",
        "weightKg": 3.2,
        "priority": "Express",
        "packageDesc": "High-Value Retail Display Consignment",
        "status": "Delivered",
        "driverId": "DRV-402",
        "createdAt": "2026-10-20 10:00",
        "estimatedDelivery": "2026-10-21 15:00",
        "history": [
            ("Order Created", "2026-10-20 10:00", "Tsim Sha Tsui Canton Road Depot", "Express security manifest initialized."),
            ("Picked Up", "2026-10-20 11:15", "Tsim Sha Tsui Harbour City", "Picked up by Ho Wan Sze (TRK-EXP-402)."),
            ("Sorting Hub (Kwai Chung)", "2026-10-20 14:20", "Kwai Chung Logistics Hub (High-Value Vault)", "Cleared security X-ray and cross-docked for HK Island Express."),
            ("Out for Delivery", "2026-10-21 10:05", "Central / Western Harbour Crossing", "Dispatched to Central IFC reception."),
            ("Delivered", "2026-10-21 13:48", "Suite 3208, Two IFC, Central", "Delivered and signed by Receiver (V. Chow). Proof of delivery archived."),
        ],
    },
    {
        "id": "LMS-2026-003",
        "senderName": "Asia Cold-Chain Pharma Supply",
        "originDistrict": "Tsing Yi Cold & Dry Warehouse",
        "receiverName": "Queen Elizabeth Hospital Pharmacy",
        "receiverPhone": "+852 3506 8888",
        "destAddress": "30 Gascoigne Road, King's Park, Yau Ma Tei, Kowloon",
        "weightKg": 28.0,
        "priority": "Express",
        "packageDesc": "Temperature-Controlled Medical Reagents (2-8°C)",
        "status": "Sorting Hub (Kwai Chung)",
        "driverId": "DRV-101",
        "createdAt": "2026-10-22 07:45",
        "estimatedDelivery": "2026-10-22 19:00",
        "history": [
            ("Order Created", "2026-10-22 07:45", "Tsing Yi Cold & Dry Warehouse", "Cold-chain telemetry sensor paired with shipment."),
            ("Picked Up", "2026-10-22 09:10", "Tsing Yi Logistics Bay 12", "Loaded onto insulated truck TRK-HK-101."),
            ("Sorting Hub (Kwai Chung)", "2026-10-22 10:35", "Kwai Chung Logistics Hub (Cold Zone B)", "Undergoing hub consolidation for afternoon Kowloon hospital run."),
        ],
    },
    {
        "id": "LMS-2026-004",
        "senderName": "Global Air Freight Forwarders",
        "originDistrict": "Chek Lap Kok Air Cargo Hub",
        "receiverName": "Mr. Marcus Leung (Apex Retail)",
        "receiverPhone": "+852 6123 9980",
        "destAddress": "Unit 1105, Millennium City 5, 418 Kwun Tong Road, Kwun Tong",
        "weightKg": 42.0,
        "priority": "Standard",
        "packageDesc": "Imported Apparel Sample Cartons (6 Boxes)",
        "status": "Picked Up",
        "driverId": "DRV-308",
        "createdAt": "2026-10-22 08:20",
        "estimatedDelivery": "2026-10-23 18:00",
        "history": [
            ("Order Created", "2026-10-22 08:20", "Chek Lap Kok Air Cargo Terminal (AAT)", "Customs clearance completed; domestic waybill issued."),
            ("Picked Up", "2026-10-22 11:00", "Chek Lap Kok Cargo Apron", "Collected by driver Hui Ka Hing (TRK-NT-308); en route to Kwai Chung."),
        ],
    },
    {
        "id": "LMS-2026-005",
        "senderName": "Kowloon Book & Media Press",
        "originDistrict": "Kwun Tong Industrial Centre",
        "receiverName": "HKMU Library Acquisitions Dept",
        "receiverPhone": "+852 2768 6777",
        "destAddress": "30 Good Shepherd Street, Ho Man Tin, Kowloon",
        "weightKg": 19.5,
        "priority": "Standard",
        "packageDesc": "Software Engineering Reference Textbooks (30 Copies)",
        "status": "Order Created",
        "driverId": "",
        "createdAt": "2026-10-22 11:50",
        "estimatedDelivery": "2026-10-24 16:00",
        "history": [
            ("Order Created", "2026-10-22 11:50", "Kwun Tong Industrial Centre Phase 1", "Order submitted via Admin Portal; awaiting fleet dispatch."),
        ],
    },
    {
        "id": "LMS-2026-006",
        "senderName": "Cyberport FinTech Hardware Lab",
        "originDistrict": "Central Business District",
        "receiverName": "Ms. Chloe Tang",
        "receiverPhone": "+852 9555 3321",
        "destAddress": "Tower 2, Grand Central, Kwun Tong, Kowloon",
        "weightKg": 5.8,
        "priority": "Standard",
        "packageDesc": "POS Terminal Prototypes",
        "status": "Order Created",
        "driverId": "",
        "createdAt": "2026-10-22 12:15",
        "estimatedDelivery": "2026-10-24 18:00",
        "history": [
            ("Order Created", "2026-10-22 12:15", "Central Exchange Square Drop-off", "Order logged; pending driver assignment."),
        ],
    },
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(force_reset=False):
    conn = get_db()
    cur = conn.cursor()

    if force_reset:
        cur.executescript(
            """
            DROP TABLE IF EXISTS tracking_history;
            DROP TABLE IF EXISTS shipments;
            DROP TABLE IF EXISTS users;
            DROP TABLE IF EXISTS drivers;
            """
        )

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS drivers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            truckId TEXT NOT NULL,
            routeZone TEXT,
            phone TEXT,
            maxCapacityKg REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'driver')),
            displayName TEXT NOT NULL,
            driverId TEXT,
            FOREIGN KEY (driverId) REFERENCES drivers(id)
        );

        CREATE TABLE IF NOT EXISTS shipments (
            id TEXT PRIMARY KEY,
            senderName TEXT NOT NULL,
            originDistrict TEXT NOT NULL,
            receiverName TEXT NOT NULL,
            receiverPhone TEXT NOT NULL,
            destAddress TEXT NOT NULL,
            weightKg REAL NOT NULL CHECK(weightKg > 0),
            priority TEXT NOT NULL,
            packageDesc TEXT,
            status TEXT NOT NULL,
            driverId TEXT,
            createdAt TEXT NOT NULL,
            estimatedDelivery TEXT,
            FOREIGN KEY (driverId) REFERENCES drivers(id)
        );

        CREATE TABLE IF NOT EXISTS tracking_history (
            logId INTEGER PRIMARY KEY AUTOINCREMENT,
            shipmentId TEXT NOT NULL,
            stage TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            location TEXT NOT NULL,
            note TEXT,
            FOREIGN KEY (shipmentId) REFERENCES shipments(id) ON DELETE CASCADE
        );
        """
    )

    # Seed initial records only if tables are empty
    driver_count = cur.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
    if driver_count == 0:
        for d in HK_DRIVERS:
            cur.execute(
                "INSERT INTO drivers VALUES (?, ?, ?, ?, ?, ?)",
                (d["id"], d["name"], d["truckId"], d["routeZone"], d["phone"], d["maxCapacityKg"]),
            )

    user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        for uname, raw_pw, role, disp, drv_id in INITIAL_USERS:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, displayName, driverId) VALUES (?, ?, ?, ?, ?)",
                (uname, generate_password_hash(raw_pw), role, disp, drv_id),
            )

    ship_count = cur.execute("SELECT COUNT(*) FROM shipments").fetchone()[0]
    if ship_count == 0:
        for o in INITIAL_ORDERS:
            cur.execute(
                "INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    o["id"], o["senderName"], o["originDistrict"], o["receiverName"],
                    o["receiverPhone"], o["destAddress"], o["weightKg"], o["priority"],
                    o["packageDesc"], o["status"], o["driverId"] or None,
                    o["createdAt"], o["estimatedDelivery"],
                ),
            )
            for stage, ts, loc, note in o["history"]:
                cur.execute(
                    "INSERT INTO tracking_history (shipmentId, stage, timestamp, location, note) VALUES (?, ?, ?, ?, ?)",
                    (o["id"], stage, ts, loc, note),
                )

    conn.commit()
    conn.close()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def generate_next_tracking_id(conn):
    rows = conn.execute("SELECT id FROM shipments WHERE id LIKE 'LMS-2026-%'").fetchall()
    max_num = 0
    for r in rows:
        try:
            num = int(r["id"].split("-")[-1])
            if num > max_num:
                max_num = num
        except ValueError:
            pass
    return f"LMS-2026-{max_num + 1:03d}"


def build_shipment_dict(conn, row):
    d = dict(row)
    d["driverId"] = d["driverId"] or ""
    logs = conn.execute(
        "SELECT stage, timestamp, location, note FROM tracking_history WHERE shipmentId = ? ORDER BY logId ASC",
        (d["id"],),
    ).fetchall()
    d["history"] = [dict(l) for l in logs]
    return d


def build_shipment_dicts(conn, rows):
    """Map many shipment rows in a single pass.

    The per-row helper costs one query per shipment (N+1); this version fetches the
    history of the whole page in batched IN queries so list endpoints stay linear.
    """
    shipments = []
    for row in rows:
        d = dict(row)
        d["driverId"] = d["driverId"] or ""
        d["history"] = []
        shipments.append(d)

    if not shipments:
        return shipments

    by_id = {d["id"]: d for d in shipments}
    ids = list(by_id)
    batch_size = 500  # stay well under SQLite's bound-parameter limit
    for start in range(0, len(ids), batch_size):
        batch = ids[start:start + batch_size]
        placeholders = ",".join("?" * len(batch))
        query = (
            "SELECT shipmentId, stage, timestamp, location, note FROM tracking_history "
            f"WHERE shipmentId IN ({placeholders}) ORDER BY logId ASC"
        )
        for log in conn.execute(query, batch):
            by_id[log["shipmentId"]]["history"].append(
                {
                    "stage": log["stage"],
                    "timestamp": log["timestamp"],
                    "location": log["location"],
                    "note": log["note"],
                }
            )
    return shipments


