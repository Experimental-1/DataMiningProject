# Olist Commerce Intelligence — Project Summary

## Purpose

The project integrates three Brazilian e-commerce sources, loads a dimensional warehouse, and applies exploratory, unsupervised, pattern-mining, and supervised-learning techniques that can be explained and defended in a DA370 presentation.

## Data and ETL

Customers, orders, and order items were validated through their real keys before integration. Missing approval and delivery timestamps were examined by order status and retained where absence has a valid lifecycle meaning. Date conversion did not invent values, and extreme positive monetary values were kept rather than treated automatically as errors.

The clean integrated dataset has the same 112,650-row grain as the order-items source. A delivered-sales subset contains 110,197 item rows across 96,478 orders.

## Warehouse

`Fact_Sales` has one row per order item and retains `OrderID` as a degenerate dimension. Four dimensions provide date, customer, product, and seller analysis. The actual SQLite database contains enforced keys and useful indexes. Fact counts and all three monetary totals reconcile to the ETL output.

## Main Findings

- 93,358 unique customers placed delivered orders.
- Delivered item value including freight is R$15,419,773.75.
- Average order value is R$159.83 and average delivery time is 12.56 days.
- São Paulo leads delivered revenue.
- Only about 3.00% of customers made more than one delivered order.
- Only 3.31% of delivered baskets contain multiple unique products.

## Data Mining Evaluation

RFM uses recency from the day after the final purchase, frequency as unique orders, and monetary value as correctly aggregated item spending. Log transformation and standard scaling reduce skew. K-Means is evaluated for `k=2` to `k=8`; hierarchical clustering and DBSCAN provide comparison on reproducible samples. The final K-Means profiles support retention, recent-customer development, and reactivation decisions.

Basket sparsity limits classical association rules. The project therefore uses the permitted frequent-pair fallback and retains 203 pairs seen in at least two delivered baskets. Support remains very low, so even high-lift pairs are treated as exploratory rather than strong general recommendations.

## Predictive Modeling

The binary target identifies orders delivered after their estimated date. The modeling table contains 96,476 unique eligible orders: 91.89% on time and 8.11% late. Class weighting addresses this measured imbalance without synthetic samples. Actual delivery date, delivery duration, delay duration, and all other outcome-revealing fields are excluded from the predictors.

All three models use the same stratified 80/20 split. Random Forest achieved the highest test F1 score at 0.3031, with 0.8115 accuracy, 0.2164 precision, 0.5054 recall, and 0.7489 ROC-AUC. Decision Tree produced higher recall at 0.6390 but lower precision and F1. The notebook therefore selects Random Forest using F1 as the primary measure, with recall and ROC-AUC as supporting evidence.

The strongest tree-based importance values include purchase month, freight value, item price, product value, purchase hour, year, and customer-state indicators. These are predictive associations and are not interpreted as causes.

## Defense Points

- The chosen fact grain prevents ambiguity and KPI inflation.
- `customer_unique_id` is used for people; `customer_id` is used for source relationships.
- Average order value is calculated after order-level aggregation.
- Missing timestamps are interpreted through business status, not removed blindly.
- Product IDs are reported honestly because categories and names are outside the selected files.
- Late-delivery models use only features reasonably available before delivery; all outcome-derived fields are excluded.
- Recall matters because a missed late order prevents proactive action, while precision controls unnecessary alerts; F1 balances both concerns.
