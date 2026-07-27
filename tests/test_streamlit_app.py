from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_streamlit_app_starts_and_renders_request_controls() -> None:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()

    assert not app.exception
    assert len(app.segmented_control) == 1
    assert app.segmented_control[0].value == "Visualize image"
    assert len(app.file_uploader) == 1
    assert app.file_uploader[0].label == "Shelf image"
    assert any(button.label == "Run visualization" for button in app.button)
