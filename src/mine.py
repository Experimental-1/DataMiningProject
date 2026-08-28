"""Run dependency-free classification, clustering, and association mining."""
from __future__ import annotations
import itertools, json, math, random, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "hotel_warehouse.db"
OUTPUT = ROOT / "output"
FEATURES = ["lead_time", "adults", "children", "weekday_nights", "weekend_nights",
            "room_price", "previous_cancellations", "special_requests", "repeated_guest"]
CLUSTER_FEATURES = ["lead_time", "adults", "children", "weekday_nights", "weekend_nights",
                    "room_price", "previous_cancellations", "special_requests"]


def read_warehouse() -> list[dict]:
    query = """SELECT f.booking_key,f.is_canceled,f.lead_time,f.adults,f.children,
      f.weekday_nights,f.weekend_nights,f.room_price,f.previous_cancellations,
      f.special_requests,s.repeated_guest,s.market_segment,s.customer_type,
      s.booking_channel,r.room_type,r.meal_plan,r.parking_required,h.hotel_type
      FROM fact_booking f JOIN dim_customer_segment s ON s.segment_key=f.segment_key
      JOIN dim_room r ON r.room_key=f.room_key
      JOIN dim_hotel_source h ON h.source_key=f.source_key"""
    with sqlite3.connect(DATABASE) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(query)]


def split(rows: list[dict], ratio: float = .25) -> tuple[list[dict], list[dict]]:
    rng, groups = random.Random(370), {0: [], 1: []}
    for row in rows: groups[row["is_canceled"]].append(row)
    train, test = [], []
    for group in groups.values():
        rng.shuffle(group); cut = max(1, round(len(group) * ratio))
        test += group[:cut]; train += group[cut:]
    return train, test


def vectors(train: list[dict], test: list[dict]):
    means = [sum(r[f] for r in train)/len(train) for f in FEATURES]
    stds = [(sum((r[f]-m)**2 for r in train)/len(train))**.5 or 1 for f,m in zip(FEATURES,means)]
    conv = lambda rows: [([1.0]+[(r[f]-m)/s for f,m,s in zip(FEATURES,means,stds)], r["is_canceled"]) for r in rows]
    return conv(train), conv(test)


def train_logistic(rows, epochs=700, rate=.08):
    weights = [0.0] * len(rows[0][0])
    for _ in range(epochs):
        gradient = [0.0] * len(weights)
        for x, y in rows:
            z = max(-30, min(30, sum(w*v for w,v in zip(weights,x))))
            error = 1/(1+math.exp(-z)) - y
            for j, value in enumerate(x): gradient[j] += error*value
        for j in range(len(weights)): weights[j] -= rate*gradient[j]/len(rows)
    return weights


def evaluate(actual, predicted):
    tn = sum(a==0 and p==0 for a,p in zip(actual,predicted)); fp = sum(a==0 and p==1 for a,p in zip(actual,predicted))
    fn = sum(a==1 and p==0 for a,p in zip(actual,predicted)); tp = sum(a==1 and p==1 for a,p in zip(actual,predicted))
    precision = tp/(tp+fp) if tp+fp else 0; recall = tp/(tp+fn) if tp+fn else 0
    return {"accuracy": (tp+tn)/len(actual), "precision": precision, "recall": recall,
            "f1_score": 2*precision*recall/(precision+recall) if precision+recall else 0,
            "confusion_matrix": {"true_negative":tn,"false_positive":fp,"false_negative":fn,"true_positive":tp},
            "test_count": len(actual)}


def _distance(a, b):
    return sum((x-y)**2 for x, y in zip(a, b))


def cluster_bookings(rows: list[dict], k: int = 3, max_iterations: int = 100) -> dict:
    """Standardize numeric booking features and group them with deterministic K-means."""
    if not rows:
        return {"algorithm": "K-means", "k": 0, "inertia": 0, "silhouette_score": 0,
                "features": CLUSTER_FEATURES, "clusters": []}
    k = max(1, min(k, len(rows)))
    means = [sum(r[f] for r in rows)/len(rows) for f in CLUSTER_FEATURES]
    stds = [(sum((r[f]-m)**2 for r in rows)/len(rows))**.5 or 1
            for f, m in zip(CLUSTER_FEATURES, means)]
    points = [[(r[f]-m)/s for f, m, s in zip(CLUSTER_FEATURES, means, stds)] for r in rows]
    k = min(k, len({tuple(point) for point in points}))

    # Farthest-first initialization is deterministic and spreads the starting centroids.
    centroids = [points[0][:]]
    while len(centroids) < k:
        index = max(range(len(points)), key=lambda i: min(_distance(points[i], c) for c in centroids))
        centroids.append(points[index][:])
    assignments = [-1] * len(points)
    iterations = 0
    for iterations in range(1, max_iterations + 1):
        updated = [min(range(k), key=lambda j: _distance(point, centroids[j])) for point in points]
        if updated == assignments:
            break
        assignments = updated
        for cluster in range(k):
            members = [p for p, label in zip(points, assignments) if label == cluster]
            if members:
                centroids[cluster] = [sum(values)/len(members) for values in zip(*members)]

    inertia = sum(_distance(point, centroids[label]) for point, label in zip(points, assignments))
    silhouettes = []
    for i, (point, label) in enumerate(zip(points, assignments)):
        own = [j for j, other in enumerate(assignments) if other == label and j != i]
        if not own or k == 1:
            silhouettes.append(0.0)
            continue
        a = sum(math.sqrt(_distance(point, points[j])) for j in own)/len(own)
        alternatives = []
        for other_label in range(k):
            other = [j for j, value in enumerate(assignments) if value == other_label]
            if other_label != label and other:
                alternatives.append(sum(math.sqrt(_distance(point, points[j])) for j in other)/len(other))
        b = min(alternatives) if alternatives else a
        silhouettes.append((b-a)/max(a, b) if max(a, b) else 0.0)

    profiles = []
    for cluster in range(k):
        indexes = [i for i, label in enumerate(assignments) if label == cluster]
        profile = {f: round(sum(rows[i][f] for i in indexes)/len(indexes), 3) for f in CLUSTER_FEATURES}
        profile.update({"cluster": cluster + 1, "size": len(indexes),
                        "cancellation_rate": round(sum(rows[i]["is_canceled"] for i in indexes)/len(indexes), 4)})
        profiles.append(profile)
    return {"algorithm": "K-means", "k": k, "features": CLUSTER_FEATURES,
            "iterations": iterations, "inertia": round(inertia, 4),
            "silhouette_score": round(sum(silhouettes)/len(silhouettes), 4), "clusters": profiles}


def _band(value: float, low: float, high: float) -> str:
    return "low" if value <= low else "medium" if value <= high else "high"


def booking_transactions(rows: list[dict]) -> list[frozenset[str]]:
    """Turn each booking into a market-basket-like set of mutually named attributes."""
    transactions = []
    for r in rows:
        total_nights = r["weekday_nights"] + r["weekend_nights"]
        transactions.append(frozenset({
            f"lead_time={_band(r['lead_time'], 30, 120)}",
            f"price={_band(r['room_price'], 75, 150)}",
            f"stay={_band(total_nights, 2, 5)}",
            f"party={'family' if r['children'] else 'adults_only'}",
            f"requests={'none' if r['special_requests'] == 0 else 'one_or_more'}",
            f"repeated_guest={'yes' if r['repeated_guest'] else 'no'}",
            f"parking={'yes' if r['parking_required'] else 'no'}",
            f"market_segment={r['market_segment']}",
            f"meal_plan={r['meal_plan']}",
            f"canceled={'yes' if r['is_canceled'] else 'no'}",
        }))
    return transactions


def association_rules(rows: list[dict], min_support: float = .08,
                      min_confidence: float = .6, min_lift: float = 1.05,
                      max_rules: int = 30) -> dict:
    """Mine one-to-one association rules using Apriori support pruning."""
    transactions = booking_transactions(rows)
    count = len(transactions)
    item_counts: dict[frozenset[str], int] = {}
    for transaction in transactions:
        for item in transaction:
            key = frozenset({item}); item_counts[key] = item_counts.get(key, 0) + 1
    frequent_items = {item: n for item, n in item_counts.items() if n/count >= min_support}
    pair_counts: dict[frozenset[str], int] = {}
    frequent_names = {next(iter(item)) for item in frequent_items}
    for transaction in transactions:
        for pair in itertools.combinations(sorted(transaction & frequent_names), 2):
            key = frozenset(pair); pair_counts[key] = pair_counts.get(key, 0) + 1
    rules = []
    for pair, pair_count in pair_counts.items():
        support = pair_count/count
        if support < min_support:
            continue
        left, right = sorted(pair)
        # Same-field rules are structurally impossible and therefore uninformative.
        if left.split("=", 1)[0] == right.split("=", 1)[0]:
            continue
        for antecedent, consequent in ((left, right), (right, left)):
            antecedent_count = item_counts[frozenset({antecedent})]
            consequent_support = item_counts[frozenset({consequent})]/count
            confidence = pair_count/antecedent_count
            lift = confidence/consequent_support
            if confidence >= min_confidence and lift >= min_lift:
                rules.append({"antecedent": [antecedent], "consequent": [consequent],
                              "support": round(support, 4), "confidence": round(confidence, 4),
                              "lift": round(lift, 4)})
    rules.sort(key=lambda rule: (rule["lift"], rule["confidence"], rule["support"]), reverse=True)
    return {"algorithm": "Apriori association rules", "transaction_count": count,
            "min_support": min_support, "min_confidence": min_confidence, "min_lift": min_lift,
            "frequent_single_itemsets": len(frequent_items), "frequent_pairs": sum(n/count >= min_support for n in pair_counts.values()),
            "rule_count": len(rules), "rules": rules[:max_rules]}


def run() -> dict:
    rows = read_warehouse()
    train, test = vectors(*split(rows))
    weights = train_logistic(train)
    predictions = [int(1/(1+math.exp(-max(-30,min(30,sum(w*v for w,v in zip(weights,x)))))) >= .5) for x,_ in test]
    metrics = evaluate([y for _,y in test], predictions)
    metrics["model"] = "Logistic Regression"; metrics["features"] = FEATURES
    metrics["standardized_coefficients"] = dict(zip(FEATURES, weights[1:]))
    metrics["clustering"] = cluster_bookings(rows)
    metrics["association_mining"] = association_rules(rows)
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps(metrics,indent=2)); return metrics


if __name__ == "__main__": run()
