from pathlib import Path

from streamlit.testing.v1 import AppTest


VIEWS = Path(__file__).resolve().parents[1] / "views"


def test_why_shows_feature_shares_and_preventive_group_rates():
    page = AppTest.from_file(str(VIEWS / "why.py"), default_timeout=40).run()
    assert not page.exception
    html = "\n".join(item.value for item in page.get("html"))
    for value in ("19.4%", "17.1%", "25.5%", "17.0%"):
        assert value in html
