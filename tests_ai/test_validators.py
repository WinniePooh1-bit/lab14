import pytest

from validators import is_valid_email, password_strength


@pytest.mark.parametrize(
    "email",
    [
        "naranbat@example.edu",
        "name@mail.example.org",
        "first.last+qa@example.co.uk",
    ],
)
def test_accepts_email_addresses_with_a_domain_suffix(email):
    assert is_valid_email(email) is True


@pytest.mark.parametrize(
    "email",
    [
        "naranbat.example.edu",
        "naranbat@@example.edu",
        "@example.edu",
        "name@example",
    ],
)
def test_rejects_addresses_that_break_the_explicit_email_rules(email):
    assert is_valid_email(email) is False


@pytest.mark.parametrize(
    "email",
    [
        "name@.com",
        "name@domain.",
        "name@domain..com",
        "name@TEST.COM",
        "name@TeSt.CoM",
    ],
)
def test_keeps_the_literal_interpretation_of_ambiguous_domain_examples(email):
    # The docstring requires a dot in the domain and blocks the exact lowercase
    # string "test.com". It does not define domain-label rules or case folding.
    assert is_valid_email(email) is True


def test_exact_lowercase_test_domain_is_rejected():
    assert is_valid_email("student@test.com") is False


def test_a_subdomain_is_not_the_exact_reserved_test_com_domain():
    assert is_valid_email("student@mail.test.com") is True


@pytest.mark.parametrize(
    ("password", "expected"),
    [
        ("short7", "weak"),
        ("1234567", "weak"),
        ("abcdefgh", "medium"),
        ("12345678", "medium"),
        ("abc12345", "strong"),
        ("Abc123!@", "strong"),
        ("1234abcd", "strong"),
        ("        ", "medium"),
    ],
)
def test_password_strength_matches_the_documented_length_and_character_rules(
    password, expected
):
    assert password_strength(password) == expected


def test_password_strength_changes_at_the_eight_character_boundary():
    assert password_strength("Abc1234") == "weak"
    assert password_strength("Abc12345") == "strong"


def test_password_with_letters_but_no_digit_is_medium():
    assert password_strength("password") == "medium"


def test_password_with_digits_but_no_letter_is_medium():
    assert password_strength("12345678") == "medium"
