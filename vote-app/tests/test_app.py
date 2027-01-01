from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

ADMIN_PASSWORD = "test-password"
POLL_ID = "main-poll"
APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _poll_toml(
    question: str = "",
    options: list[str] | None = None,
    descriptions: list[str] | None = None,
) -> str:
    opts = options if options is not None else [""] * 8
    option_lines = "\n".join(f'  "{_escape(option)}",' for option in opts)
    text = f'question = "{_escape(question)}"\noptions = [\n{option_lines}\n]\n'
    if descriptions is not None:
        description_lines = "\n".join(
            f'  "{_escape(item)}",' for item in descriptions
        )
        text += f"descriptions = [\n{description_lines}\n]\n"
    return text


def _eight_options() -> list[str]:
    return [f"选手{i}" for i in range(1, 9)]


@pytest.fixture(autouse=True)
def isolated_app(tmp_path, monkeypatch):
    db_path = tmp_path / "votes.db"
    config_path = tmp_path / "poll.toml"
    config_path.write_text(_poll_toml(), encoding="utf-8")
    monkeypatch.setenv("VOTE_DB_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("VOTE_ADMIN_PASSWORD", ADMIN_PASSWORD)
    monkeypatch.setenv("VOTE_POLL_CONFIG", str(config_path))
    st.cache_resource.clear()
    st.cache_data.clear()
    yield config_path
    st.cache_resource.clear()
    st.cache_data.clear()


def _login_admin() -> AppTest:
    at = AppTest.from_file(APP).run()
    at.switch_page("app_pages/admin.py").run()
    at.text_input(key="admin_password").set_value(ADMIN_PASSWORD)
    at.button(key="admin_login_submit").click().run()
    assert not at.exception
    return at


def _enter_qq(qq: str) -> AppTest:
    voter = AppTest.from_file(APP).run()
    voter.text_input(key="voter_qq_input").set_value(qq)
    voter.button(key="voter_qq_submit").click().run()
    assert not voter.exception
    return voter


def _choose_and_confirm(voter: AppTest, option_index: int) -> AppTest:
    voter.button(key=f"option_{option_index}").click().run()
    assert not voter.exception
    voter.button(key="confirm_vote").click().run()
    assert not voter.exception
    return voter


def test_empty_poll_created_and_hidden_from_voters(isolated_app):
    admin = _login_admin()
    assert any("投票（待填写）" in markdown.value for markdown in admin.markdown)
    assert not any(
        button.key is not None and button.key.startswith("close_")
        for button in admin.button
    )
    voter = _enter_qq("123456789")
    assert any("暂时没有可参与的投票" in info.value for info in voter.info)


def test_invalid_qq_is_rejected():
    for bad_qq in ("12ab", "1234", "012345"):
        voter = AppTest.from_file(APP).run()
        voter.text_input(key="voter_qq_input").set_value(bad_qq)
        voter.button(key="voter_qq_submit").click().run()
        assert not voter.exception
        assert any("QQ 号格式不正确" in error.value for error in voter.error)
        assert not any(
            button.key == "option_0" for button in voter.button
        )


def test_one_qq_one_vote_and_admin_records(isolated_app):
    question = "谁是最佳歌手？"
    isolated_app.write_text(_poll_toml(question, _eight_options()), encoding="utf-8")
    admin = _login_admin()
    assert any(f"**{question}**" in m.value for m in admin.markdown)

    voter = _enter_qq("123456789")
    assert any(question in sub.value for sub in voter.subheader)
    for index in range(8):
        assert voter.button(key=f"option_{index}") is not None
    assert voter.button(key="confirm_vote").disabled

    # Selecting another option replaces the previous choice.
    voter.button(key="option_0").click().run()
    assert not voter.exception
    assert any("已选择：**选手1**" in c.value for c in voter.caption)
    voter.button(key="option_1").click().run()
    assert not voter.exception
    assert any("已选择：**选手2**" in c.value for c in voter.caption)

    voter.button(key="confirm_vote").click().run()
    assert not voter.exception
    assert any(
        "123456789" in s.value and "选手2" in s.value for s in voter.success
    )
    assert voter.metric[0].value == "1"
    assert "选手1 · 0 票" in voter.progress[0].text
    assert "选手2 · 1 票（100%）" in voter.progress[1].text

    # Same QQ number in a brand-new browser session is still blocked.
    again = _enter_qq("123456789")
    assert not again.exception
    assert not any(
        button.key is not None and button.key.startswith("option_")
        for button in again.button
    )
    assert any(
        "123456789" in s.value and "选手2" in s.value for s in again.success
    )
    assert again.metric[0].value == "1"

    # A different QQ number casts one vote on another option.
    other = _enter_qq("987654321")
    _choose_and_confirm(other, 7)
    assert other.metric[0].value == "2"
    assert "选手8 · 1 票（50%）" in other.progress[7].text

    # Admin page shows the QQ vote records.
    admin.run()
    assert not admin.exception
    assert admin.dataframe
    records = admin.dataframe[0].value
    assert list(records.columns) == ["QQ号", "所选选项", "投票时间"]
    assert set(records["QQ号"]) == {"123456789", "987654321"}
    assert set(records["所选选项"]) == {"选手2", "选手8"}


def test_config_update_applies_after_clearing_votes(isolated_app):
    isolated_app.write_text(
        _poll_toml("旧问题？", ["A", "B", "C", "D", "E", "F", "G", "H"]),
        encoding="utf-8",
    )
    admin = _login_admin()
    voter = _enter_qq("123456789")
    _choose_and_confirm(voter, 0)
    assert voter.metric[0].value == "1"

    isolated_app.write_text(
        _poll_toml("新问题？", ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛"]),
        encoding="utf-8",
    )
    admin.run()
    assert not admin.exception
    assert any("**旧问题？**" in m.value for m in admin.markdown)
    assert any("已有票数" in w.value for w in admin.warning)
    assert not any("**新问题？**" in m.value for m in admin.markdown)

    admin.button(key=f"reset_{POLL_ID}").click().run()
    assert not admin.exception
    admin.button(key="confirm_reset").click().run()
    assert not admin.exception
    assert any("**新问题？**" in m.value for m in admin.markdown)
    assert any("0 票 · 8 个选项" in c.value for c in admin.caption)

    fresh = _enter_qq("123456789")
    assert any("新问题？" in sub.value for sub in fresh.subheader)
    assert fresh.metric[0].value == "0"
    assert fresh.progress == []
    assert fresh.button(key="option_0") is not None


def test_option_descriptions_are_shown_under_each_option(isolated_app):
    descriptions = [f"选项{i}的说明文字" for i in range(1, 9)]
    isolated_app.write_text(
        _poll_toml("带说明的投票？", _eight_options(), descriptions),
        encoding="utf-8",
    )
    admin = _login_admin()
    assert any("**带说明的投票？**" in m.value for m in admin.markdown)

    voter = _enter_qq("123456789")
    caption_texts = [c.value for c in voter.caption]
    for description in descriptions:
        assert any(description in text for text in caption_texts)

    _choose_and_confirm(voter, 0)
    assert voter.metric[0].value == "1"
    assert any("123456789" in s.value and "选手1" in s.value for s in voter.success)


def test_invalid_descriptions_show_warning(isolated_app):
    isolated_app.write_text(
        _poll_toml("说明数量不对？", _eight_options(), ["说明1", "说明2"]),
        encoding="utf-8",
    )
    admin = _login_admin()
    assert any("投票（待填写）" in m.value for m in admin.markdown)
    assert any("descriptions 必须正好有 8 项" in w.value for w in admin.warning)


def test_invalid_config_shows_warning_and_creates_placeholder(isolated_app):
    # Question filled but one of the 8 options is still empty.
    options = _eight_options()
    options[3] = ""
    isolated_app.write_text(_poll_toml("只有七个选项？", options), encoding="utf-8")
    admin = _login_admin()
    assert any("投票（待填写）" in m.value for m in admin.markdown)
    assert any("需要正好 8 个非空选项" in w.value for w in admin.warning)


def test_broken_config_does_not_wipe_existing_poll(isolated_app):
    isolated_app.write_text(
        _poll_toml("原来的问题？", _eight_options()), encoding="utf-8"
    )
    admin = _login_admin()
    assert any("**原来的问题？**" in m.value for m in admin.markdown)

    isolated_app.write_text("this is not valid toml [[[", encoding="utf-8")
    admin.run()
    assert not admin.exception
    assert any("**原来的问题？**" in m.value for m in admin.markdown)
    assert any("解析失败" in w.value for w in admin.warning)
