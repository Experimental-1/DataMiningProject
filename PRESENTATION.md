# Presentation Outline

1. **Business problem** - Why advance cancellation prediction helps hotels.
2. **Three data sources** - Their schemas, common fields, and provenance.
3. **ETL** - Extract, clean, standardize, append, and audit.
4. **Star schema** - Fact-table grain and four dimensions.
5. **Warehouse demonstration** - Open SQLite and execute the example query.
6. **Data mining models** - Logistic regression, K-means clusters, and association rules.
7. **Evaluation and dashboard** - Classification metrics, silhouette/inertia, support/confidence/lift, and trends.
8. **Insights and limitations** - Operational recommendations and cross-source caveats.

During the defense, emphasize that datasets are combined by a standardized union, not by pretending that
unrelated booking IDs identify the same guests.
