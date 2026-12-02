"""Print row counts and columns for the PolyLingo CSV datasets."""
import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent

def main():
    for path in sorted(DATA_DIR.glob("*.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            columns = ", ".join(reader.fieldnames or []) or "(none)"
            count = sum(1 for _ in reader)
        print(f"{path.name}: {count} rows")
        print(f"  Columns: {columns}")


if __name__ == "__main__":
    main()

