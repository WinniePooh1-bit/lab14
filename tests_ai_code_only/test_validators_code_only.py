"""Кодын тайлбарыг харалгүй, одоогийн ажиглагдах зан төлөвийг шалгасан багц."""


from validators import is_valid_email, password_strength


def test_email_without_at_sign_is_rejected():
    assert is_valid_email("student.example.edu") is False


def test_email_with_one_at_sign_is_accepted_by_the_current_implementation():
    assert is_valid_email("student@example.edu") is True


def test_reserved_test_domain_is_rejected_in_lowercase():
    assert is_valid_email("student@test.com") is False


def test_password_shorter_than_eight_characters_is_weak():
    assert password_strength("abc1234") == "weak"


def test_eight_letters_without_digits_are_medium():
    assert password_strength("abcdefgh") == "medium"


def test_eight_digits_without_letters_are_medium():
    assert password_strength("12345678") == "medium"


def test_password_with_letters_and_digits_is_strong():
    assert password_strength("abc12345") == "strong"


def test_password_at_the_minimum_length_is_not_weak():
    assert password_strength("abcdefgh") != "weak"


def test_password_result_is_one_of_the_three_documented_labels():
    assert password_strength("Abc12345") in {"weak", "medium", "strong"}


def test_email_function_returns_a_boolean_for_normal_string_input():
    assert isinstance(is_valid_email("student@example.edu"), bool)
