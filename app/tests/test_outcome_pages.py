from pathlib import Path

from streamlit.testing.v1 import AppTest

import core


VIEWS = Path(__file__).resolve().parents[1] / "views"


def test_why_shows_policy_counts_and_real_reminders():
    page = AppTest.from_file(str(VIEWS / "why.py"), default_timeout=40).run()
    assert not page.exception
    table = page.table[0].value
    assert table["검증 인원"].str.split("명").str[0].tolist() == ["5,809", "1,250", "326", "1,584"]
    assert table["예시 메시지"].str.split(" · ").str[0].tolist() == ["보리", "다온", "하늘", "소라"]
    assert "24.8시간" in table.iloc[2]["예시 메시지"]
    html = "\n".join(item.value for item in page.get("html"))
    for value in ("19.4%", "17.1%", "25.5%", "17.0%", "82.9%", "225.1일"):
        assert value in html


def test_results_keep_test_precision_and_each_input_case_visible():
    page = AppTest.from_file(str(VIEWS / "results.py"), default_timeout=40).run()
    assert not page.exception
    counts = core.load_meta()["confusion"]["test"]
    html = "\n".join(item.value for item in page.get("html"))
    assert "67.6%" in html
    assert f'{counts["tp"]:,} / {counts["tp"] + counts["fp"]:,}건' in html
    assert f'{counts["tp"]:,} / {counts["tp"] + counts["fn"]:,}' in html
    assert [len(table.value) for table in page.table] == [4, 7, 6]
    for table in page.table:
        assert table.value.columns.tolist() == ["경우", "입력 요약", "기대 동작", "결과", "판정"]
        assert table.value["입력 요약"].str.len().min() > 0
        assert set(table.value["판정"]) == {"통과"}
