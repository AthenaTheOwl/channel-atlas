from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


def test_quarter_selection_filter_and_scenario_editor():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert any("Public financing disclosures" in header.value for header in app.subheader)
    assert any("Closed December 18, 2026" in section.label for section in app.expander)
    assert any("Venture formed" in section.label for section in app.expander)
    assert app.metric[0].value == app.metric[3].value == "$7.05B"
    app.multiselect[0].set_value([]).run()
    assert app.dataframe[0].value.empty

    app.selectbox[0].select("2026q3").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 10
    assert app.metric[0].value == app.metric[3].value == "$13.87B"
