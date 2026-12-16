"""Sum the example's UTC interval-energy readings into a new output file."""

import argparse
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    total = Decimal(0)
    count = 0
    with args.source.open(newline="") as source:
        for row in csv.DictReader(source):
            timestamp = datetime.fromisoformat(row["timestamp_utc"])
            if timestamp.utcoffset() != timedelta(0):
                raise ValueError("Expected UTC timestamps with an explicit offset")
            energy = Decimal(row["energy_kwh"])
            if not energy.is_finite() or energy < 0:
                raise ValueError("Expected finite, non-negative interval energy in kWh")
            total += energy
            count += 1
    if count == 0:
        raise ValueError("Expected at least one interval reading")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["total_energy_kwh"])
        writer.writerow([total])
    print(f"Processed {count} readings totalling {total} kWh into {args.output}")


if __name__ == "__main__":
    main()
