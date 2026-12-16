#!/usr/bin/env python3
"""Лаб 14, Ажил 5: DATA_DICTIONARY.md-ийн дагуу ажилтны CSV шалгах."""

import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

AS_OF = date(2026, 9, 1)
STALE_BEFORE = date(2024, 9, 1)

REQUIRED_FIELDS = (
    "staff_id", "lastname", "firstname", "unit_id", "unit_name",
    "job_title", "education", "email", "hire_date", "updated_at",
)
MISSING_VALUES = {"", "-", "0", "мэдээлэл байхгүй"}

JOB_TITLES = {
    "Профессор", "Дэд профессор", "Ахлах багш", "Багш", "Туслах багш",
    "Мэргэжилтэн", "Ахлах мэргэжилтэн", "Нягтлан бодогч", "Номын санч",
    "Инженер", "Менежер",
}
EDUCATIONS = {"Бакалавр", "Магистр", "Доктор"}

STAFF_ID_RE = re.compile(r"^S\d{5}$")
CYRILLIC_NAME_RE = re.compile(r"^[А-Яа-яЁёӨҮөү-]+$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$")
PHONE_RE = re.compile(r"^\d{4}$")
ROOM_RE = re.compile(r"^\d{3}[а-яёөү]?$")

RULE_META = {
    "U1": ("Бүх талбараараа ижил мөрийн доод хуулбар", "Uniqueness", "Экспорт / эх систем",
           "Давхардсан мөрийг үүсгэж буй эх хүснэгт эсвэл экспортын JOIN-ийг шалгах."),
    "U2": ("Нэг staff_id өөр хүнд давхар олгогдсон", "Uniqueness", "Эх систем",
           "Ажилтны үндсэн бүртгэлд ID-г нэг хүнд нэг удаа олгодог болгох."),
    "C1": ("Заавал талбар хоосон эсвэл орлуулагч утгатай", "Completeness", "Эх систем",
           "Эх бүртгэлийн форм дээр шаардлагатай утгыг бөглүүлж, placeholder оруулахыг хориглох."),
    "V1": ("staff_id нь S + 5 орон хэлбэргүй", "Validity", "Эх систем",
           "Ажилтны ID үүсгэдэг эх системийн формат шалгалтыг засах."),
    "V2": ("И-мэйл локал@домэйн.tld хэлбэргүй", "Validity", "Эх систем",
           "И-мэйл бүртгэх үед нэг хаяг, домэйн хэсгийн форматыг шалгах."),
    "V3": ("Дотоод утас яг 4 орон биш", "Validity", "Экспорт / эх систем",
           "Дотоод утасны утгыг текстээр дөрвөн оронтой хадгалж, экспортод алдагдуулахгүй байх."),
    "V4": ("Өрөөний дугаарын формат буруу", "Validity", "Эх систем",
           "Өрөөний дугаарыг 3 орон болон шаардлагатай бол нэг кирилл жижиг үсгээр хязгаарлах."),
    "V5": ("Огнооны формат буруу эсвэл hire_date as-of огнооноос хойш", "Validity", "Эх систем",
           "Огноог эх системд бодит календарийн огноо хэлбэрээр хадгалж, ирээдүйн ажилд орсон өдрийг шалгах."),
    "S1": ("Нэр кирилл үсэг/зураасны дүрэм эсвэл зайны дүрэм зөрчсөн", "Consistency", "Эх систем",
           "Нэрийг оруулах үеийн кирилл тэмдэгт ба зайны баталгаажуулалтыг нэмэх."),
    "S2": ("job_title зөвшөөрөгдсөн жагсаалтад байхгүй", "Consistency", "Эх систем",
           "Албан тушаалыг чөлөөт текстээр бус, хяналттай жагсаалтаас сонгуулах."),
    "S3": ("education зөвшөөрөгдсөн гурван утгын аль нь ч биш", "Consistency", "Эх систем",
           "Боловсролын түвшнийг зөвхөн тольд заасан гурван утгаар хадгалах."),
    "A1": ("unit_id лавлахад байхгүй", "Accuracy", "Эх систем",
           "Нэгжийн ID-г units лавлахтай гадаад түлхүүрээр холбох."),
    "A2": ("unit_name нь unit_id-ийн лавлах нэртэй яг таарахгүй", "Accuracy", "Эх систем",
           "unit_name-ийг гараар бичүүлэхгүй, unit_id-ээс эх системд автоматаар бөглөх."),
    "T1": ("updated_at нь 2024-09-01-ээс өмнө", "Timeliness", "Эх систем",
           "Ажилтны бүртгэлийг эзэмшигч нэгжээр нь шинэчилж, өөрчлөлт бүрийн огноог эх системд тэмдэглэх."),
}


def _text(value):
    return (value or "").strip()


def _is_missing(value):
    normalized = _text(value).casefold().replace("v", "ү")
    return normalized in MISSING_VALUES


def load(path):
    """CSV мөрүүдийг (эх файлын мөрийн дугаар, dict) хэлбэрээр уншина."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            (line_number, row)
            for line_number, row in enumerate(csv.DictReader(handle), start=2)
        ]


def check_uniqueness(rows):
    found = []
    seen_rows = set()
    seen_ids = {}

    for line_number, row in rows:
        key = tuple(row.values())
        if key in seen_rows:
            found.append((line_number, "U1: яг ижил мөрийн доод хуулбар"))
        seen_rows.add(key)

        staff_id = _text(row.get("staff_id"))
        person = (_text(row.get("lastname")), _text(row.get("firstname")))
        if staff_id and staff_id in seen_ids and seen_ids[staff_id] != person:
            found.append((line_number, "U2: staff_id өөр хүнд давхар олгогдсон"))
        elif staff_id:
            seen_ids.setdefault(staff_id, person)

    return found


def check_completeness(rows):
    found = []
    for line_number, row in rows:
        for field in REQUIRED_FIELDS:
            if _is_missing(row.get(field)):
                found.append((line_number, f"C1: {field} утгагүй"))
    return found


def _parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def check_validity(rows):
    found = []
    for line_number, row in rows:
        staff_id = row.get("staff_id") or ""
        if not _is_missing(staff_id) and not STAFF_ID_RE.fullmatch(staff_id):
            found.append((line_number, "V1: staff_id S + 5 орон биш"))

        email = row.get("email") or ""
        if not _is_missing(email) and not EMAIL_RE.fullmatch(email):
            found.append((line_number, "V2: email формат буруу"))

        phone = row.get("ext_phone") or ""
        if phone and not _is_missing(phone) and not PHONE_RE.fullmatch(phone):
            found.append((line_number, "V3: ext_phone яг 4 орон биш"))

        room = row.get("room") or ""
        if room and not _is_missing(room) and not ROOM_RE.fullmatch(room):
            found.append((line_number, "V4: room формат буруу"))

        for field in ("hire_date", "updated_at"):
            value = row.get(field) or ""
            if _is_missing(value):
                continue
            parsed = _parse_date(value)
            if parsed is None:
                found.append((line_number, f"V5: {field} огнооны формат буруу"))
            elif field == "hire_date" and parsed > AS_OF:
                found.append((line_number, "V5: hire_date as-of огнооноос хойш"))

    return found


def check_consistency(rows):
    found = []
    for line_number, row in rows:
        for field in ("lastname", "firstname"):
            value = row.get(field) or ""
            if not _is_missing(value) and not CYRILLIC_NAME_RE.fullmatch(value):
                found.append((line_number, f"S1: {field} кирилл/зураасны дүрэм зөрчсөн"))

        job_title = row.get("job_title") or ""
        if not _is_missing(job_title) and job_title not in JOB_TITLES:
            found.append((line_number, "S2: job_title жагсаалтад байхгүй"))

        education = row.get("education") or ""
        if not _is_missing(education) and education not in EDUCATIONS:
            found.append((line_number, "S3: education жагсаалтад байхгүй"))

    return found


def check_accuracy(rows, units):
    found = []
    for line_number, row in rows:
        unit_id = row.get("unit_id") or ""
        unit_name = row.get("unit_name") or ""
        if _is_missing(unit_id) or _is_missing(unit_name):
            continue

        if unit_id not in units:
            found.append((line_number, "A1: unit_id лавлахад байхгүй"))
        elif unit_name != units[unit_id]:
            found.append((line_number, "A2: unit_name лавлахтай таарахгүй"))

    return found


def check_timeliness(rows):
    found = []
    for line_number, row in rows:
        value = row.get("updated_at") or ""
        if _is_missing(value):
            continue
        parsed = _parse_date(value)
        if parsed is not None and parsed < STALE_BEFORE:
            found.append((line_number, "T1: updated_at хуучирсан"))
    return found


def k_anonymity(rows, qi=("unit_id", "job_title", "education")):
    """QI хослол яг нэг мөрт таардаг мөрийн дугааруудыг буцаана."""
    keys = {}
    counts = Counter()

    for line_number, row in rows:
        key = tuple(_text(row.get(field)) for field in qi)
        keys[line_number] = key
        counts[key] += 1

    return [line for line, key in keys.items() if counts[key] == 1]


DIMENSIONS = (
    ("Uniqueness", check_uniqueness),
    ("Completeness", check_completeness),
    ("Validity", check_validity),
    ("Consistency", check_consistency),
    ("Accuracy", check_accuracy),
    ("Timeliness", check_timeliness),
)


def _write_dq_report(all_findings, total, output_path="DQ_REPORT.md"):
    grouped = defaultdict(set)
    examples = defaultdict(list)

    for findings in all_findings.values():
        for line_number, reason in findings:
            code = reason.split(":", 1)[0]
            grouped[code].add(line_number)
            if line_number not in examples[code]:
                examples[code].append(line_number)

    lines = [
        "# Өгөгдлийн чанарын тайлан",
        "",
        "Энэ тайланг check_staff.py нь DATA_DICTIONARY.md болон ажилтны CSV-ээс автоматаар үүсгэсэн.",
        "",
        "| Хэмжүүр | Дүрэм | Зөрчилтэй мөр | Жишээ мөр | Хаана засах вэ | Үндэслэл |",
        "|---|---|---:|---|---|---|",
    ]

    for code in sorted(RULE_META):
        description, dimension, location, reason = RULE_META[code]
        affected = sorted(grouped.get(code, set()))
        sample = ", ".join(map(str, affected[:8])) if affected else "—"
        lines.append(
            f"| {dimension} | {code}: {description} | {len(affected)} | "
            f"{sample} | {location} | {reason} |"
        )

    lines += [
        "",
        f"Нийт өгөгдлийн мөр: {total}. Нэг дүрмийн хүрээнд мөрийг давхар тоолохгүй; "
        "өөр өөр дүрмийн зөрчил нэг мөр дээр зэрэг тохиолдож болно.",
        "",
        "Засварын ерөнхий зарчим: боломжтой бол өгөгдлийг экспортын дараа гараар янзлахын "
        "оронд эх бүртгэлийн систем дээр баталгаажуулалт хийх нь дараагийн хуулбаруудад "
        "алдаа дамжих эрсдэлийг бууруулна.",
        "",
    ]
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")


def run(staff_path, units_path):
    rows = load(staff_path)
    unit_rows = load(units_path)
    units = {(row.get("unit_id") or ""): (row.get("unit_name") or "") for _, row in unit_rows}

    all_findings = {}
    summary = {}

    for dimension, function in DIMENSIONS:
        findings = function(rows, units) if dimension == "Accuracy" else function(rows)
        all_findings[dimension] = findings
        affected_lines = sorted({line for line, _ in findings})
        summary[dimension] = len(affected_lines)

        print(f"\n== {dimension} ==")
        for line_number, reason in findings:
            print(f"Мөр {line_number}: {reason}")
        print(f"Зөрчилтэй давтагдашгүй мөр: {len(affected_lines)}")

    total = len(rows)
    print(f"\nДҮГНЭЛТ (нийт {total} мөр)")
    print(f"{'Хэмжүүр':<16}{'Зөрчилтэй мөр':>16}{'Оноо':>10}")
    for dimension, _ in DIMENSIONS:
        count = summary[dimension]
        score = 100 * (total - count) / total if total else 100
        print(f"{dimension:<16}{count:>16}{score:>9.1f}%")

    unique_lines = k_anonymity(rows)
    print(
        "\nk-anonymity (unit_id, job_title, education): "
        f"k=1 мөрийн тоо {len(unique_lines)}"
    )
    print(f"k=1 мөрүүд: {', '.join(map(str, unique_lines))}")

    _write_dq_report(all_findings, total)
    print("\nDQ_REPORT.md файл шинэчлэгдлээ.")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Хэрэглээ: python3 check_staff.py staff.csv units.csv")
    run(sys.argv[1], sys.argv[2])
