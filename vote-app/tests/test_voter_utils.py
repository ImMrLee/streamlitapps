from voter_utils import is_valid_qq, normalize_qq


def test_normalize_qq_trims_whitespace():
    assert normalize_qq(" 123456789 ") == "123456789"


def test_valid_qq_numbers():
    for qq in ("12345", "123456789", "12345678901"):
        assert is_valid_qq(qq)


def test_invalid_qq_numbers():
    for qq in ("1234", "012345", "123456789012", "12ab56789", "", "   "):
        assert not is_valid_qq(qq)
