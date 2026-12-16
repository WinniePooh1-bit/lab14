#!/usr/bin/env python3
"""Багана бүрийн өвөрмөц болон хоосон утгын тоог хэвлэнэ."""

import csv
import sys
from pathlib import Path


def profile(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []

    print(f"Файл: {path}")
    print(f"Өгөгдлийн мөр: {len(rows)}")
    print(f"{'Багана':<16}{'Өвөрмөц утга':>16}{'Хоосон':>10}")
    for field in fields:
        values = [(row.get(field) or "").strip() for row in rows]
        unique_count = len(set(values))
        blank_count = sum(not value for value in values)
        print(f"{field:<16}{unique_count:>16}{blank_count:>10}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Хэрэглээ: python3 profile_staff.py staff.csv")
    profile(sys.argv[1])
