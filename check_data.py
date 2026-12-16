#!/usr/bin/env python3
"""CSV синтетик хэрэглэгчийн өгөгдөлд хийх энгийн чанарын шалгалт."""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

EXPECTED_HEADERS = ["name", "email", "age", "country", "role"]
EXPECTED_ROWS = 20
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def check_file(path):
    issues = []
    email_rows = defaultdict(list)

    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []

        if headers != EXPECTED_HEADERS:
            issues.append(
                f"Толгой мөр буруу байна: {headers!r}; хүлээгдэж буй нь {EXPECTED_HEADERS!r}"
            )

        rows = list(reader)

    if len(rows) != EXPECTED_ROWS:
        issues.append(
            f"Мөрийн тоо {len(rows)} байна; {EXPECTED_ROWS} байх ёстой."
        )

    for line_number, row in enumerate(rows, start=2):
        for field in EXPECTED_HEADERS:
            value = (row.get(field) or "").strip()
            if not value:
                issues.append(f"Мөр {line_number}: {field} хоосон байна.")

        email = (row.get("email") or "").strip()
        if email:
            if not EMAIL_PATTERN.fullmatch(email):
                issues.append(f"Мөр {line_number}: email={email!r} формат буруу.")
            email_rows[email.casefold()].append(line_number)

        age_text = (row.get("age") or "").strip()
        if age_text:
            try:
                age = int(age_text)
            except ValueError:
                issues.append(f"Мөр {line_number}: age={age_text!r} бүхэл тоо биш.")
            else:
                if not 0 < age < 120:
                    issues.append(f"Мөр {line_number}: age={age} нь 0 < age < 120 мужаас гадуур.")

    for email, line_numbers in sorted(email_rows.items()):
        if len(line_numbers) > 1:
            issues.append(
                f"Мөр {', '.join(map(str, line_numbers))}: {email} и-мэйл давхардсан."
            )

    print(f"Файл: {path}")
    print(f"Нийт өгөгдлийн мөр: {len(rows)} (шаардлага: {EXPECTED_ROWS})")
    if issues:
        print(f"Илэрсэн асуудал: {len(issues)}")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("Илэрсэн асуудал: 0")
        print("Шалгалт амжилттай дууслаа.")
    return issues


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Хэрэглээ: python3 check_data.py users.csv")
    errors = check_file(sys.argv[1])
    raise SystemExit(1 if errors else 0)
