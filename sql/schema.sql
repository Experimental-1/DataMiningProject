PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_booking;
DROP TABLE IF EXISTS dim_customer_segment;
DROP TABLE IF EXISTS dim_room;
DROP TABLE IF EXISTS dim_hotel_source;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    day INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    quarter INTEGER NOT NULL,
    year INTEGER NOT NULL,
    season TEXT NOT NULL
);

CREATE TABLE dim_hotel_source (
    source_key INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    source_file TEXT NOT NULL,
    hotel_type TEXT NOT NULL,
    UNIQUE(source_name, source_file, hotel_type)
);

CREATE TABLE dim_room (
    room_key INTEGER PRIMARY KEY AUTOINCREMENT,
    room_type TEXT NOT NULL,
    meal_plan TEXT NOT NULL,
    parking_required INTEGER NOT NULL CHECK (parking_required IN (0, 1)),
    UNIQUE(room_type, meal_plan, parking_required)
);

CREATE TABLE dim_customer_segment (
    segment_key INTEGER PRIMARY KEY AUTOINCREMENT,
    market_segment TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    booking_channel TEXT NOT NULL,
    repeated_guest INTEGER NOT NULL CHECK (repeated_guest IN (0, 1)),
    UNIQUE(market_segment, customer_type, booking_channel, repeated_guest)
);

CREATE TABLE fact_booking (
    booking_key INTEGER PRIMARY KEY AUTOINCREMENT,
    source_booking_id TEXT NOT NULL,
    date_key INTEGER NOT NULL,
    source_key INTEGER NOT NULL,
    room_key INTEGER NOT NULL,
    segment_key INTEGER NOT NULL,
    lead_time INTEGER NOT NULL CHECK (lead_time >= 0),
    adults INTEGER NOT NULL CHECK (adults >= 0),
    children INTEGER NOT NULL CHECK (children >= 0),
    weekday_nights INTEGER NOT NULL CHECK (weekday_nights >= 0),
    weekend_nights INTEGER NOT NULL CHECK (weekend_nights >= 0),
    room_price REAL NOT NULL CHECK (room_price >= 0),
    previous_cancellations INTEGER NOT NULL CHECK (previous_cancellations >= 0),
    special_requests INTEGER NOT NULL CHECK (special_requests >= 0),
    is_canceled INTEGER NOT NULL CHECK (is_canceled IN (0, 1)),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (source_key) REFERENCES dim_hotel_source(source_key),
    FOREIGN KEY (room_key) REFERENCES dim_room(room_key),
    FOREIGN KEY (segment_key) REFERENCES dim_customer_segment(segment_key),
    UNIQUE(source_key, source_booking_id)
);

CREATE INDEX idx_fact_date ON fact_booking(date_key);
CREATE INDEX idx_fact_source ON fact_booking(source_key);
CREATE INDEX idx_fact_canceled ON fact_booking(is_canceled);
