"""Generate three small, clearly labelled demo files in the Kaggle source schemas."""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hotel"


def _canceled(rng: random.Random, lead: int, price: float, requests: int, previous: int) -> int:
    score = -2.0 + lead / 95 + price / 230 + previous * 0.8 - requests * 0.55
    probability = 1 / (1 + math.exp(-score))
    return int(rng.random() < probability)


def _write(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def generate(rows_per_source: int = 200) -> None:
    """Create runnable demo inputs. Real Kaggle CSVs may replace these files."""
    RAW.mkdir(parents=True, exist_ok=True)
    rng = random.Random(370)
    common = []
    for i in range(rows_per_source * 3):
        adults = rng.choice([1, 2, 2, 2, 3])
        children = rng.choice([0, 0, 0, 1, 2])
        weekend = rng.randint(0, 3)
        weekday = rng.randint(1, 7)
        lead = rng.randint(1, 330)
        year = rng.choice([2017, 2018, 2019])
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        price = round(rng.uniform(55, 240), 2)
        previous = rng.choice([0, 0, 0, 0, 1, 2])
        requests = rng.randint(0, 4)
        canceled = _canceled(rng, lead, price, requests, previous)
        common.append((adults, children, weekend, weekday, lead, year, month, day,
                       price, previous, requests, canceled))

    rows1 = []
    for i, x in enumerate(common[:rows_per_source]):
        a, c, we, wd, lead, y, m, d, price, prev, req, cancel = x
        rows1.append(["City Hotel" if i % 2 else "Resort Hotel", cancel, lead, y, m, d,
                      we, wd, a, "" if i == 7 else c, "BB", "Online TA", "TA/TO", 0,
                      prev, "A", "Transient", price, i % 5 == 0, req, f"HB1-{i:05d}"])
    _write(RAW / "hotel_bookings.csv", ["hotel", "is_canceled", "lead_time",
           "arrival_date_year", "arrival_date_month", "arrival_date_day_of_month",
           "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children",
           "meal", "market_segment", "distribution_channel", "is_repeated_guest",
           "previous_cancellations", "reserved_room_type", "customer_type", "adr",
           "required_car_parking_spaces", "total_of_special_requests", "booking_id"], rows1)

    rows2 = []
    for i, x in enumerate(common[rows_per_source:rows_per_source * 2]):
        a, c, we, wd, lead, y, m, d, price, prev, req, cancel = x
        rows2.append([f"INN{i:05d}", a, c, we, wd, "Meal Plan 1", i % 6 == 0,
                      "Room_Type 1", lead, y, m, d, "Online", 0, prev, 0, price, req,
                      "Canceled" if cancel else "Not_Canceled"])
    _write(RAW / "Hotel_Reservations.csv", ["Booking_ID", "no_of_adults",
           "no_of_children", "no_of_weekend_nights", "no_of_week_nights",
           "type_of_meal_plan", "required_car_parking_space", "room_type_reserved",
           "lead_time", "arrival_year", "arrival_month", "arrival_date",
           "market_segment_type", "repeated_guest", "no_of_previous_cancellations",
           "no_of_previous_bookings_not_canceled", "avg_price_per_room",
           "no_of_special_requests", "booking_status"], rows2)

    rows3 = []
    for i, x in enumerate(common[rows_per_source * 2:]):
        a, c, we, wd, lead, y, m, d, price, prev, req, cancel = x
        rows3.append([f"BCP{i:05d}", a, c, we, wd, "Meal Plan 2", i % 7 == 0,
                      "Room 2", lead, y, m, d, "Offline", 0, prev, price, req, cancel])
    _write(RAW / "booking.csv", ["id", "n_adults", "n_children", "weekend_nights",
           "week_nights", "meal_plan", "car_parking_space", "room_type", "lead_time",
           "year", "month", "date", "market_segment", "repeated_guest",
           "previous_cancellations", "avg_room_price", "special_requests", "status"], rows3)
    print(f"Generated {rows_per_source * 3} DEMO bookings in {RAW}")


if __name__ == "__main__":
    generate()
