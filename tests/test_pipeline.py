import sqlite3, unittest
from src.generate_raw_data import generate
from src.etl import DATABASE, run as run_etl
from src.mine import run as run_mining

class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        generate(rows_per_source=80); cls.stats=run_etl(); cls.metrics=run_mining()
    def test_three_sources_integrated(self):
        self.assertEqual(self.stats["loaded"],240)
        self.assertEqual(len(self.stats["by_source"]),3)
    def test_star_schema_and_keys(self):
        with sqlite3.connect(DATABASE) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM fact_booking").fetchone()[0],240)
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_model_metrics(self):
        for key in ("accuracy","precision","recall","f1_score"):
            self.assertGreaterEqual(self.metrics[key],0); self.assertLessEqual(self.metrics[key],1)
    def test_clustering(self):
        result = self.metrics["clustering"]
        self.assertEqual(result["algorithm"], "K-means")
        self.assertEqual(sum(c["size"] for c in result["clusters"]), 240)
        self.assertGreaterEqual(result["silhouette_score"], -1)
        self.assertLessEqual(result["silhouette_score"], 1)
    def test_association_mining(self):
        result = self.metrics["association_mining"]
        self.assertEqual(result["transaction_count"], 240)
        for rule in result["rules"]:
            self.assertGreaterEqual(rule["support"], result["min_support"])
            self.assertGreaterEqual(rule["confidence"], result["min_confidence"])
            self.assertGreaterEqual(rule["lift"], result["min_lift"])

if __name__ == "__main__": unittest.main()
