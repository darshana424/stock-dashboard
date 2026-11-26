from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_runs_in_demo_mode():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    # switch on demo mode (the toggle) and re-run
    at.sidebar.toggle[0].set_value(True).run()
    assert not at.exception
    assert len(at.metric) >= 5          # price/high/low/volume/volatility cards rendered
    assert not at.error
