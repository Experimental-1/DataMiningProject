"""Run demo data -> ETL -> mining -> dashboard. Use --real to keep real CSVs."""
import sys
from src.generate_raw_data import generate
from src.etl import run as run_etl
from src.mine import run as run_mining
from src.dashboard import run as run_dashboard

if __name__ == "__main__":
    if "--real" not in sys.argv:
        generate()
    run_etl()
    run_mining()
    run_dashboard()
    print("Done. Open output/dashboard.html and data/hotel_warehouse.db.")
