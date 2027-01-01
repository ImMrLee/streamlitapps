from poll_utils import OPTION_COUNT, validate_poll_content


def _options() -> list[str]:
    return [f"选项{i}" for i in range(1, OPTION_COUNT + 1)]


def test_valid_content():
    assert validate_poll_content("哪个选项最好？", _options()) is None


def test_requires_question():
    assert validate_poll_content("", _options()) is not None


def test_requires_exactly_eight_options():
    assert validate_poll_content("哪个选项最好？", _options()[:7]) is not None
    assert validate_poll_content("哪个选项最好？", _options() + ["多出来的"]) is not None


def test_rejects_duplicate_options():
    options = _options()
    options[1] = options[0]
    assert validate_poll_content("哪个选项最好？", options) is not None


def test_rejects_long_question_and_options():
    assert validate_poll_content("问" * 201, _options()) is not None
    options = _options()
    options[0] = "好" * 101
    assert validate_poll_content("哪个选项最好？", options) is not None
