# Hotel Booking Data Warehouse - Schema Example and Data Dictionary

## Purpose and grain

The warehouse combines compatible reservation records from three source CSV files. The **grain** of
`fact_booking` is: **one row represents one hotel booking from one source dataset**. Records are appended
after source-specific column names and values have been standardized; they are not assumed to describe
the same customer across sources.

## Visual star schema

```text
                         dim_date
                            |
dim_hotel_source --- fact_booking --- dim_room
                            |
                  dim_customer_segment
```

`fact_booking` is the central table containing numeric measures and the cancellation outcome. Each
dimension describes a business perspective used to filter or group those measures.

## `dim_date`

One row per arrival date. Example: `20180714 | 2018-07-14 | 14 | 7 | July | 3 | 2018 | Summer`.

| Column | Type | Key | Brief description |
|---|---|---|---|
| `date_key` | INTEGER | PK | Surrogate-style date identifier in `YYYYMMDD` form; referenced by the fact table. |
| `full_date` | TEXT | Unique | Complete ISO arrival date (`YYYY-MM-DD`). |
| `day` | INTEGER | | Day of the month, from 1 to 31. |
| `month` | INTEGER | | Numeric month, from 1 to 12. |
| `month_name` | TEXT | | Readable month name for dashboard labels. |
| `quarter` | INTEGER | | Calendar quarter, from 1 to 4. |
| `year` | INTEGER | | Arrival year. |
| `season` | TEXT | | Derived season: Winter, Spring, Summer, or Autumn. |

## `dim_hotel_source`

One row per unique dataset-file-hotel combination. Example:
`1 | Hotel Booking Demand | hotel_bookings.csv | City Hotel`.

| Column | Type | Key | Brief description |
|---|---|---|---|
| `source_key` | INTEGER | PK | Warehouse-generated identifier referenced by bookings. |
| `source_name` | TEXT | | Readable Kaggle dataset/source name. |
| `source_file` | TEXT | | Raw CSV filename used during extraction and auditing. |
| `hotel_type` | TEXT | | Hotel category supplied by the source, or `Unspecified` when unavailable. |

## `dim_room`

One row per unique combination of room characteristics. Example:
`1 | Room_Type 1 | Meal Plan 1 | 1`.

| Column | Type | Key | Brief description |
|---|---|---|---|
| `room_key` | INTEGER | PK | Warehouse-generated room-profile identifier. |
| `room_type` | TEXT | | Standardized room category or encoded room label. |
| `meal_plan` | TEXT | | Meal option included with the reservation. |
| `parking_required` | INTEGER | | `1` when parking was requested and `0` otherwise. |

## `dim_customer_segment`

One row per unique customer/booking segment profile. Example:
`1 | Online | Transient | TA/TO | 0`.

| Column | Type | Key | Brief description |
|---|---|---|---|
| `segment_key` | INTEGER | PK | Warehouse-generated segment identifier. |
| `market_segment` | TEXT | | Market category such as Online, Corporate, Direct, or Offline. |
| `customer_type` | TEXT | | Booking relationship such as Transient, Contract, or Group. |
| `booking_channel` | TEXT | | Channel through which the reservation was distributed. |
| `repeated_guest` | INTEGER | | `1` for a returning guest and `0` for a first-time/unknown guest. |

## `fact_booking`

One row per source booking. Example:
`1 | HB1-00001 | 20180714 | 2 | 1 | 1 | 75 | 2 | 0 | 3 | 1 | 110.50 | 0 | 2 | 0`.

| Column | Type | Key | Brief description |
|---|---|---|---|
| `booking_key` | INTEGER | PK | Warehouse-generated unique booking identifier. |
| `source_booking_id` | TEXT | Degenerate dimension | Identifier from the source file; generated from row number if absent. |
| `date_key` | INTEGER | FK | Links to the booking arrival date in `dim_date`. |
| `source_key` | INTEGER | FK | Links to the originating dataset and hotel in `dim_hotel_source`. |
| `room_key` | INTEGER | FK | Links to room, meal, and parking attributes in `dim_room`. |
| `segment_key` | INTEGER | FK | Links to customer and distribution attributes. |
| `lead_time` | INTEGER | Measure | Days between reservation creation and arrival. |
| `adults` | INTEGER | Measure | Number of adults included in the booking. |
| `children` | INTEGER | Measure | Number of children included in the booking. |
| `weekday_nights` | INTEGER | Measure | Number of Monday-Friday nights booked. |
| `weekend_nights` | INTEGER | Measure | Number of Saturday-Sunday nights booked. |
| `room_price` | REAL | Measure | Average room price per night in the source currency, normally euros. |
| `previous_cancellations` | INTEGER | Measure | Earlier cancellations recorded for the guest/profile. |
| `special_requests` | INTEGER | Measure | Number of special requests attached to the reservation. |
| `is_canceled` | INTEGER | Outcome | Mining target: `1` means cancelled and `0` means not cancelled. |

## Example analytical query

```sql
SELECT d.year, d.month_name, s.hotel_type,
       COUNT(*) AS total_bookings,
       ROUND(AVG(f.is_canceled) * 100, 2) AS cancellation_rate
FROM fact_booking AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_hotel_source AS s ON s.source_key = f.source_key
GROUP BY d.year, d.month, s.hotel_type
ORDER BY d.year, d.month, s.hotel_type;
```

The query demonstrates the warehouse design: measures come from the fact table, while readable grouping
attributes come from dimensions.
