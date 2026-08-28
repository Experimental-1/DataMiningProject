# Integrated Hotel Booking Warehouse and Cancellation Prediction - Report Draft

## 1. Problem

Hotel cancellations create revenue and planning uncertainty. This project integrates three related
reservation datasets into a dimensional warehouse and predicts whether a booking will be cancelled.

## 2. Data and ETL

Three CSV schemas are extracted separately. Source-specific mappings standardize names such as `adr` and
`avg_price_per_room` into `room_price`. The pipeline normalizes binary labels, repairs missing child counts,
validates dates and guest totals, removes duplicate source identifiers, and records source provenance.

## 3. Warehouse

The SQLite star schema contains `fact_booking` at one-row-per-source-booking grain, surrounded by date,
hotel/source, room, and customer-segment dimensions. See `DATA_WAREHOUSE_DICTIONARY.md` for every column.

## 4. Data mining and evaluation

A logistic-regression classifier uses only information available before the outcome. The data is split
75/25 with stratification. Report accuracy, precision, recall, F1-score, the confusion matrix, and the
standardized coefficients from `output/metrics.json` after running the real Kaggle inputs.

K-means clustering standardizes numeric booking attributes and separates bookings into three behavioral
groups. It is evaluated with inertia and silhouette score; profiles include size, average attributes, and
cancellation rate. Association mining represents each booking as categorical items and generates pair
rules using Apriori support pruning. Rules are filtered by support, confidence, and lift and ranked by
lift. Final interpretations must be regenerated from real inputs.

## 5. Dashboard and interpretation

The HTML dashboard presents overall bookings, cancellation rate, average price, source comparisons,
monthly cancellation rates, and model performance. Findings generated from demo data are illustrative;
the final submitted conclusions must use real data.

## 6. Limitations

The source datasets may represent different hotels, periods, and populations. Their union does not imply
that records refer to shared customers. Duplicate/republication checks and source provenance must be
documented before submission.
