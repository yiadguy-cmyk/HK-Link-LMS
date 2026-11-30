"""Domain services: lifecycle rules, transition metadata and data masking."""

import re


# Strict 5-stage parcel lifecycle (FR-05 & NFR-02)
LIFECYCLE_STAGES = [
    "Order Created",
    "Picked Up",
    "Sorting Hub (Kwai Chung)",
    "Out for Delivery",
    "Delivered",
]

def get_transition_metadata(conn, order, next_stage):
    drv_text = "Duty Courier"
    if order.get("driverId"):
        drv = conn.execute("SELECT name, truckId FROM drivers WHERE id = ?", (order["driverId"],)).fetchone()
        if drv:
            drv_text = f"{drv['name']} ({drv['truckId']})"

    if next_stage == "Picked Up":
        return (
            order["originDistrict"],
            f"Parcel collected from sender by {drv_text} and scanned into handheld terminal.",
        )
    if next_stage == "Sorting Hub (Kwai Chung)":
        return (
            "Kwai Chung Logistics Hub (Automated Sorting Terminal 4)",
            "Arrived at Kwai Chung primary sorting facility; weight verified and routed to destination cage.",
        )
    if next_stage == "Out for Delivery":
        return (
            f"En Route to {order['destAddress']}",
            f"Dispatched for final-mile delivery with {drv_text}. Customer SMS notification sent.",
        )
    if next_stage == "Delivered":
        return (
            order["destAddress"],
            f"Successfully delivered and signed by {order['receiverName']}. Electronic Proof of Delivery (ePOD) archived.",
        )
    return (order["originDistrict"], f"Status updated to {next_stage}.")


def mask_phone(phone):
    """Keep only the last four digits of a contact number (NFR-04 privacy)."""
    digits = re.sub(r"\D", "", phone or "")
    return f"****{digits[-4:]}" if len(digits) >= 4 else "****"


