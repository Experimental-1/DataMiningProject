# Integrated Hotel Booking Warehouse and Cancellation Prediction

This DA 370 project integrates three hotel-reservation CSV schemas, cleans and standardizes them, loads a
SQLite star-schema warehouse, runs classification, clustering, and association-rule mining, evaluates the
results, and produces a self-contained HTML dashboard.

## Quick start with demonstration data

```powershell
python run_project.py
python -m unittest discover -s tests -v
```

Open `output/dashboard.html` and inspect `data/hotel_warehouse.db` with SQLite Browser.

## Running with the real Kaggle files

Download and place these exact filenames in `data/raw/hotel/`:

1. `hotel_bookings.csv` - Hotel Booking Demand.
2. `Hotel_Reservations.csv` - Hotel Reservations Dataset.
3. `booking.csv` - Hotel Booking Cancellation Prediction.

Then run:

```powershell
python run_project.py --real
```

The `--real` flag is important: without it, the program generates small reproducible demo files and
overwrites files with those three names. Confirm that the third file is not a republished duplicate before
using it in the final report. If its actual headers differ, extend the aliases in `src/etl.py`.

## Pipeline

```text
Three CSV schemas -> Extract -> Standardize/clean -> SQLite star schema
                                                       |          |
                                                       v          v
                                     Logistic regression, K-means, association rules
                                                       |          |
                                                       v          v
                                                   Metrics    HTML dashboard
```

The ETL harmonizes equivalent fields, converts cancellation labels to 0/1, fixes missing child counts,
rejects invalid dates and zero-guest bookings, removes within-source duplicate IDs, creates dimension
keys, and loads the central fact table. It deliberately excludes post-outcome fields such as final
reservation status dates from model features to prevent target leakage.

## Important files

- `DATA_WAREHOUSE_DICTIONARY.md`: requested visual schema, example records, and description of every column.
- `sql/schema.sql`: executable star-schema definition.
- `src/generate_raw_data.py`: demonstration inputs in three source schemas.
- `src/etl.py`: source adapters, cleaning, integration, and SQLite loading.
- `src/mine.py`: logistic regression, K-means clustering, association rules, and evaluation metrics.
- `src/dashboard.py`: warehouse queries and HTML visualization.
- `tests/test_pipeline.py`: end-to-end and integrity checks.

## Outputs

- `data/hotel_warehouse.db`: implemented SQLite data warehouse.
- `output/metrics.json`: accuracy, precision, recall, F1, confusion matrix, and coefficients.
- `output/dashboard.html`: standalone dashboard.

## Model features

The model uses lead time, guest counts, weekday/weekend nights, room price, previous cancellations,
special requests, and repeated-guest status. Standardization parameters are learned only from the training
partition. A fixed, stratified 75/25 split makes evaluation repeatable.

## Clustering and association mining

K-means standardizes eight numeric booking attributes, creates three reproducible booking clusters, and
reports inertia, silhouette score, cluster sizes, average feature profiles, and cancellation rates.
Association mining converts bookings into categorical transactions (lead time, price, stay length, party
type, requests, repeat status, parking, segment, meal, and cancellation) and uses Apriori support pruning
to report rules passing configurable support, confidence, and lift thresholds.

## Limitations

The included input rows are synthetic demonstration data and must not be presented as real findings. Final
results must be regenerated with the downloaded Kaggle files. Combining sources through a standardized
union supports broad analysis, but differences between their populations and collection methods should be
discussed in the report.
