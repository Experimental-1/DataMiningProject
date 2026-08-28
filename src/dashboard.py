"""Build a self-contained HTML dashboard from the booking warehouse."""
from __future__ import annotations
import html, json, sqlite3
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def run() -> Path:
    metrics=json.loads((ROOT/"output"/"metrics.json").read_text(encoding="utf-8"))
    with sqlite3.connect(ROOT/"data"/"hotel_warehouse.db") as con:
        total,canceled,price=con.execute("SELECT COUNT(*),SUM(is_canceled),AVG(room_price) FROM fact_booking").fetchone()
        sources=list(con.execute("""SELECT s.source_name,COUNT(*),ROUND(AVG(f.is_canceled)*100,1)
          FROM fact_booking f JOIN dim_hotel_source s USING(source_key) GROUP BY s.source_name"""))
        months=list(con.execute("""SELECT d.month_name,COUNT(*),ROUND(AVG(f.is_canceled)*100,1)
          FROM fact_booking f JOIN dim_date d USING(date_key) GROUP BY d.month ORDER BY d.month"""))
    src_rows="".join(f"<tr><td>{html.escape(n)}</td><td>{c}</td><td>{r}%</td></tr>" for n,c,r in sources)
    max_rate=max(r for _,_,r in months) or 1
    bars="".join(f'<div class="barrow"><span>{m}</span><div class="bar" style="width:{r/max_rate*100:.0f}%">{r}%</div></div>' for m,_,r in months)
    cm=metrics["confusion_matrix"]
    clustering=metrics["clustering"]
    cluster_rows="".join(f"<tr><td>{c['cluster']}</td><td>{c['size']}</td><td>{c['lead_time']:.1f}</td><td>{c['room_price']:.1f}</td><td>{c['cancellation_rate']:.1%}</td></tr>" for c in clustering["clusters"])
    association=metrics["association_mining"]
    rule_rows="".join(f"<tr><td>{html.escape(', '.join(r['antecedent']))}</td><td>{html.escape(', '.join(r['consequent']))}</td><td>{r['support']:.1%}</td><td>{r['confidence']:.1%}</td><td>{r['lift']:.2f}</td></tr>" for r in association["rules"][:10])
    if not rule_rows:
        rule_rows='<tr><td colspan="5">No rules met the configured thresholds.</td></tr>'
    page=f'''<!doctype html><html><head><meta charset="utf-8"><title>Hotel Cancellation Dashboard</title><style>
body{{font:15px Arial;margin:0;background:#f3f6fa;color:#172033}}main{{max-width:1050px;margin:auto;padding:30px}}h1{{color:#174f66}}.cards{{display:flex;gap:14px;flex-wrap:wrap}}.card{{background:white;padding:19px;border-radius:10px;box-shadow:0 2px 8px #ccd5df;margin:14px 0;flex:1;min-width:170px}}.metric{{font-size:1.9rem;color:#117a8b}}table{{border-collapse:collapse;width:100%}}th,td{{padding:9px;border:1px solid #d8e0e8;text-align:left}}.barrow{{display:grid;grid-template-columns:85px 1fr;gap:8px;margin:7px}}.bar{{background:#16899a;color:white;padding:6px;border-radius:3px;box-sizing:border-box}}</style></head><body><main>
<h1>Hotel Booking Cancellation Dashboard</h1><p>Integrated analysis from the SQLite star-schema warehouse.</p>
<div class="cards"><section class="card"><div class="metric">{total}</div>Bookings</section><section class="card"><div class="metric">{canceled/total:.1%}</div>Cancellation rate</section><section class="card"><div class="metric">€{price:.2f}</div>Average room price</section></div>
<div class="cards"><section class="card"><h2>Model evaluation</h2><p>Accuracy: {metrics['accuracy']:.1%}</p><p>Precision: {metrics['precision']:.1%}</p><p>Recall: {metrics['recall']:.1%}</p><p>F1: {metrics['f1_score']:.1%}</p></section><section class="card"><h2>Confusion matrix</h2><table><tr><th>TN</th><th>FP</th><th>FN</th><th>TP</th></tr><tr><td>{cm['true_negative']}</td><td>{cm['false_positive']}</td><td>{cm['false_negative']}</td><td>{cm['true_positive']}</td></tr></table></section></div>
<section class="card"><h2>Integrated sources</h2><table><tr><th>Dataset</th><th>Bookings</th><th>Cancellation rate</th></tr>{src_rows}</table></section><section class="card"><h2>Cancellation rate by arrival month</h2>{bars}</section>
<section class="card"><h2>Booking clusters (K-means)</h2><p>k={clustering['k']}; silhouette score={clustering['silhouette_score']:.3f}; inertia={clustering['inertia']:.1f}</p><table><tr><th>Cluster</th><th>Bookings</th><th>Avg. lead time</th><th>Avg. price</th><th>Cancellation rate</th></tr>{cluster_rows}</table></section>
<section class="card"><h2>Association rules</h2><p>{association['rule_count']} rules met support &ge; {association['min_support']:.0%}, confidence &ge; {association['min_confidence']:.0%}, and lift &ge; {association['min_lift']:.2f}. Showing the strongest 10.</p><table><tr><th>If (antecedent)</th><th>Then (consequent)</th><th>Support</th><th>Confidence</th><th>Lift</th></tr>{rule_rows}</table></section>
</main></body></html>'''
    path=ROOT/"output"/"dashboard.html"; path.write_text(page,encoding="utf-8"); print(f"Dashboard written to {path}"); return path


if __name__ == "__main__": run()
