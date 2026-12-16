import pytest

from check_staff import (
    check_accuracy,
    check_completeness,
    check_consistency,
    check_timeliness,
    check_uniqueness,
    check_validity,
    k_anonymity,
)


def row(**overrides):
    base = {
        "staff_id": "S10001",
        "lastname": "Бат",
        "firstname": "Болд",
        "unit_id": "U01",
        "unit_name": "Компьютерийн ухааны тэнхим",
        "job_title": "Багш",
        "education": "Магистр",
        "email": "bold.b@example.edu",
        "ext_phone": "1234",
        "room": "304",
        "hire_date": "2015-09-01",
        "updated_at": "2026-03-01",
    }
    base.update(overrides)
    return base


def rows_of(*dicts):
    return [(line, item) for line, item in enumerate(dicts, start=2)]


def test_u1_finds_the_lower_copy_of_an_exact_duplicate():
    assert [line for line, _ in check_uniqueness(rows_of(row(), row()))] == [3]


def test_u1_and_u2_ignore_two_distinct_clean_records():
    second = row(staff_id="S10002", firstname="Сүх", email="sukh.b@example.edu")
    assert check_uniqueness(rows_of(row(), second)) == []


def test_u2_finds_a_staff_id_reused_for_another_person():
    second = row(lastname="Сүх", firstname="Дорж")
    assert any(reason.startswith("U2") for _, reason in check_uniqueness(rows_of(row(), second)))


def test_completeness_finds_a_missing_required_email():
    assert any(
        line == 2 and reason.startswith("C1")
        for line, reason in check_completeness(rows_of(row(email="")))
    )


def test_completeness_does_not_require_optional_phone_or_room():
    clean = row(ext_phone="", room="")
    assert check_completeness(rows_of(clean)) == []


def test_validity_finds_bad_email_phone_and_future_hire_date():
    bad = row(email="bad-address", ext_phone="123", hire_date="2027-01-01")
    codes = {reason.split(":", 1)[0] for _, reason in check_validity(rows_of(bad))}
    assert {"V2", "V3", "V5"} <= codes


def test_validity_accepts_a_clean_row_and_valid_optional_room():
    clean = row(lastname="Өлзий-Үүр", firstname="Өлзий", room="321ө", ext_phone="0042")
    assert check_validity(rows_of(clean)) == []


def test_consistency_finds_latin_homoglyph_and_unlisted_education():
    bad = row(firstname="Tэмүүлэн", education="магистр")
    codes = {reason.split(":", 1)[0] for _, reason in check_consistency(rows_of(bad))}
    assert {"S1", "S3"} <= codes


def test_consistency_accepts_cyrillic_name_with_a_hyphen_and_controlled_values():
    clean = row(lastname="Бат-Эрдэнэ", firstname="Оюун", education="Магистр")
    assert check_consistency(rows_of(clean)) == []


def test_accuracy_finds_unknown_unit_and_wrong_unit_name():
    bad_id = row(unit_id="U99", unit_name="Тодорхойгүй")
    bad_name = row(staff_id="S10002", unit_id="U01", unit_name="Программ хангамжийн тэнхим")
    codes = {
        reason.split(":", 1)[0]
        for _, reason in check_accuracy(
            rows_of(bad_id, bad_name),
            {"U01": "Компьютерийн ухааны тэнхим"},
        )
    }
    assert {"A1", "A2"} <= codes


def test_accuracy_does_not_flag_a_matching_reference_value():
    clean = row()
    assert check_accuracy(
        rows_of(clean),
        {"U01": "Компьютерийн ухааны тэнхим"},
    ) == []


def test_timeliness_flags_only_dates_before_the_two_year_cutoff():
    items = rows_of(
        row(updated_at="2024-08-31"),
        row(staff_id="S10002", updated_at="2024-09-01"),
    )
    findings = check_timeliness(items)
    assert [line for line, _ in findings] == [2]


def test_timeliness_accepts_a_recent_update_date():
    assert check_timeliness(rows_of(row(updated_at="2026-09-01"))) == []


def test_k_anonymity_returns_only_singleton_quasi_identifier_groups():
    first = row(staff_id="S10001")
    second = row(staff_id="S10002")
    third = row(staff_id="S10003", unit_id="U02")
    assert k_anonymity(rows_of(first, second, third)) == [4]


def test_k_anonymity_returns_no_singletons_when_every_pair_repeats():
    first = row(staff_id="S10001")
    second = row(staff_id="S10002")
    assert k_anonymity(rows_of(first, second)) == []


def test_consistency_accepts_mongolian_cyrillic_letters_o_and_u():
    clean = row(lastname="Өлзий", firstname="Үүр", room="321ө")
    assert check_consistency(rows_of(clean)) == []


def test_consistency_catches_leading_and_trailing_spaces_in_names():
    dirty = row(lastname=" Бат", firstname="Болд ")
    codes = {reason.split(":", 1)[0] for _, reason in check_consistency(rows_of(dirty))}
    assert codes == {"S1"}


def test_consistency_requires_exact_controlled_list_values():
    dirty = row(job_title="Багш ", education="магистр")
    codes = {reason.split(":", 1)[0] for _, reason in check_consistency(rows_of(dirty))}
    assert {"S2", "S3"} <= codes


def test_validity_does_not_trim_a_malformed_email_phone_or_date():
    dirty = row(email="bold@example.edu ", ext_phone="1234 ", hire_date="2015-09-01 ")
    codes = {reason.split(":", 1)[0] for _, reason in check_validity(rows_of(dirty))}
    assert {"V2", "V3", "V5"} <= codes
