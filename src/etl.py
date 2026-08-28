"""Extract three hotel-booking CSV schemas, standardize them, and load SQLite."""
from __future__ import annotations

import csv
import sqlite3
from calendar import month_name
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hotel"
DATABASE = ROOT / "data" / "hotel_warehouse.db"

SOURCES = {
    "hotel_bookings.csv": "Hotel Booking Demand",
    "Hotel_Reservations.csv": "Hotel Reservations Dataset",
    "booking.csv": "Hotel Booking Cancellation Prediction",
}


def _first(row: dict[str, str], *names: str, default: str = "") -> str:
    lower = {k.lower(): (v or "") for k, v in row.items()}
    for name in names:
        if name.lower() in lower and lower[name.lower()].strip() != "":
            return lower[name.lower()].strip()
    return default


def _integer(value: str, default: int = 0) -> int:
    try:
        return max(0, int(float(value)))
    except (ValueError, TypeError):
        return default


def _number(value: str, default: float = 0.0) -> float:
    try:
        return max(0.0, float(value))
    except (ValueError, TypeError):
        return default


def _binary(value: str) -> int:
    return int(value.strip().lower().replace("_", " ") in {
        "1", "yes", "true", "canceled", "cancelled"
    })


def _season(month: int) -> str:
    return ("Winter" if month in (12, 1, 2) else "Spring" if month in (3, 4, 5)
            else "Summer" if month in (6, 7, 8) else "Autumn")


def extract() -> list[tuple[Path, dict[str, str]]]:
    rows = []
    for filename in SOURCES:
        path = RAW / filename
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows.extend((path, row) for row in csv.DictReader(file))
    if not rows:
        raise FileNotFoundError(f"No supported hotel CSV files found in {RAW}")
    return rows


def transform(extracted: list[tuple[Path, dict[str, str]]]) -> tuple[list[dict], dict]:
    clean, seen = [], set()
    stats = {"read": len(extracted), "loaded": 0, "rejected": 0,
             "duplicates": 0, "missing_values_fixed": 0, "by_source": {}}
    for row_number, (path, row) in enumerate(extracted, 1):
        source = SOURCES[path.name]
        source_id = _first(row, "booking_id", "id", default=f"ROW-{row_number}")
        identity = (source, source_id)
        if identity in seen:
            stats["duplicates"] += 1
            continue
        year = _integer(_first(row, "arrival_date_year", "arrival_year", "year"))
        month = _integer(_first(row, "arrival_date_month", "arrival_month", "month"))
        day = _integer(_first(row, "arrival_date_day_of_month", "arrival_date", "date"))
        try:
            arrival = date(year, month, day)
        except ValueError:
            stats["rejected"] += 1
            continue
        adults = _integer(_first(row, "adults", "no_of_adults", "n_adults"))
        raw_children = _first(row, "children", "no_of_children", "n_children")
        if raw_children == "":
            stats["missing_values_fixed"] += 1
        children = _integer(raw_children)
        if adults + children == 0:
            stats["rejected"] += 1
            continue
        clean.append({
            "source_booking_id": source_id,
            "source_name": source,
            "source_file": path.name,
            "hotel_type": _first(row, "hotel", default="Unspecified"),
            "arrival": arrival,
            "room_type": _first(row, "reserved_room_type", "room_type_reserved", "room_type", default="Unknown"),
            "meal_plan": _first(row, "meal", "type_of_meal_plan", "meal_plan", default="Unknown"),
            "parking_required": _binary(_first(row, "required_car_parking_spaces", "required_car_parking_space", "car_parking_space")),
            "market_segment": _first(row, "market_segment", "market_segment_type", default="Unknown"),
            "customer_type": _first(row, "customer_type", default="Unknown"),
            "booking_channel": _first(row, "distribution_channel", default="Unknown"),
            "repeated_guest": _binary(_first(row, "is_repeated_guest", "repeated_guest")),
            "lead_time": _integer(_first(row, "lead_time")),
            "adults": adults,
            "children": children,
            "weekday_nights": _integer(_first(row, "stays_in_week_nights", "no_of_week_nights", "week_nights")),
            "weekend_nights": _integer(_first(row, "stays_in_weekend_nights", "no_of_weekend_nights", "weekend_nights")),
            "room_price": _number(_first(row, "adr", "avg_price_per_room", "avg_room_price")),
            "previous_cancellations": _integer(_first(row, "previous_cancellations", "no_of_previous_cancellations")),
            "special_requests": _integer(_first(row, "total_of_special_requests", "no_of_special_requests", "special_requests")),
            "is_canceled": _binary(_first(row, "is_canceled", "booking_status", "status")),
        })
        seen.add(identity)
        stats["by_source"][source] = stats["by_source"].get(source, 0) + 1
    stats["loaded"] = len(clean)
    return clean, stats


def load(rows: list[dict]) -> None:
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE) as con:
        con.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        dates = sorted({r["arrival"] for r in rows})
        con.executemany("INSERT INTO dim_date VALUES (?,?,?,?,?,?,?,?)", [
            (int(d.strftime("%Y%m%d")), d.isoformat(), d.day, d.month, month_name[d.month],
             (d.month - 1) // 3 + 1, d.year, _season(d.month)) for d in dates])
        for r in rows:
            con.execute("INSERT OR IGNORE INTO dim_hotel_source(source_name,source_file,hotel_type) VALUES (?,?,?)",
                        (r["source_name"], r["source_file"], r["hotel_type"]))
            con.execute("INSERT OR IGNORE INTO dim_room(room_type,meal_plan,parking_required) VALUES (?,?,?)",
                        (r["room_type"], r["meal_plan"], r["parking_required"]))
            con.execute("INSERT OR IGNORE INTO dim_customer_segment(market_segment,customer_type,booking_channel,repeated_guest) VALUES (?,?,?,?)",
                        (r["market_segment"], r["customer_type"], r["booking_channel"], r["repeated_guest"]))
        source_keys = {(a, b, c): k for k, a, b, c in con.execute("SELECT source_key,source_name,source_file,hotel_type FROM dim_hotel_source")}
        room_keys = {(a, b, c): k for k, a, b, c in con.execute("SELECT room_key,room_type,meal_plan,parking_required FROM dim_room")}
        segment_keys = {(a, b, c, d): k for k, a, b, c, d in con.execute("SELECT segment_key,market_segment,customer_type,booking_channel,repeated_guest FROM dim_customer_segment")}
        insert = """INSERT INTO fact_booking(source_booking_id,date_key,source_key,room_key,segment_key,
            lead_time,adults,children,weekday_nights,weekend_nights,room_price,
            previous_cancellations,special_requests,is_canceled) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
        for r in rows:
            con.execute(insert, (r["source_booking_id"], int(r["arrival"].strftime("%Y%m%d")),
                source_keys[(r["source_name"],r["source_file"],r["hotel_type"])],
                room_keys[(r["room_type"],r["meal_plan"],r["parking_required"])],
                segment_keys[(r["market_segment"],r["customer_type"],r["booking_channel"],r["repeated_guest"])],
                r["lead_time"],r["adults"],r["children"],r["weekday_nights"],r["weekend_nights"],
                r["room_price"],r["previous_cancellations"],r["special_requests"],r["is_canceled"]))


def run() -> dict:
    rows, stats = transform(extract())
    load(rows)
    print(f"ETL complete: {stats}")
    return stats


if __name__ == "__main__":
    run()
