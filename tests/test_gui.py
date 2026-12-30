"""Optional desktop regression; pytest skips it without Qt Essentials."""
import os
import runpy
import time
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from colorsplit.gui import Window


def _idle(app, window, seconds=60):
    end = time.monotonic() + seconds
    while window.work is not None and time.monotonic() < end:
        app.processEvents()
        # QTest's Python binding can keep scheduling on the GUI thread.
        # Release the GIL between pumps so the real Python worker can finish.
        time.sleep(0.01)
    worker = window.work
    assert worker is None, (
        f"Desktop work timed out (operation={worker.mode}, "
        f"running={worker.isRunning()}, {window.summary.text()})"
    )
    app.processEvents()


def test_desktop_load_split_preview_and_export(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks" / "controls.py"))
    controls["generate"](tmp_path)
    source = tmp_path / "control__stacked-two.glb"
    target = tmp_path / "desktop-result.zip"
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **kw: (str(source), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **kw: (str(target), ""))
    window = Window()
    window.show()
    try:
        assert not window.analyze_button.isEnabled()
        assert not window.export_button.isEnabled()
        QTest.mouseClick(window.open_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        assert window.model is not None, window.report.toPlainText()
        assert window.analyze_button.isEnabled()
        assert len(window.preview._layers) == 1
        QTest.mouseClick(window.analyze_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        assert window.result is not None, window.report.toPlainText()
        assert window.export_button.isEnabled(), window.report.toPlainText()
        assert len(window.preview._layers) >= 2
        window.explode_slider.setValue(60)
        assert window.preview._explosion == 0.6
        QTest.mouseClick(window.export_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        with zipfile.ZipFile(target) as zipf:
            assert zipf.testzip() is None
            assert len([n for n in zipf.namelist() if n.lower().endswith(".stl")]) >= 2
        window.gap.setValue(0.35)
        assert window.result is None
        assert not window.export_button.isEnabled()
        assert len(window.preview._layers) == 1
        window.load_path(str(tmp_path / "control__disconnected-three.glb"))
        _idle(app, window)
        QTest.mouseClick(window.analyze_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        assert window.result.report["status"] == "refused"
        assert not window.export_button.isEnabled()
        assert not window.explode_slider.isEnabled()
    finally:
        _idle(app, window)
        window.close()


def test_desktop_exposes_base_color_filter_scope(tmp_path):
    from test_gltf_base_color_filter import _sampler, _scene, _write

    app = QApplication.instance() or QApplication([])
    header, binary = _scene(tmp_path)
    header["textures"][0]["sampler"] = 0
    header["samplers"] = [_sampler(9729, 9729)]
    linear = _write(tmp_path/"linear.glb", header, binary)
    header["samplers"] = [_sampler(None, 9728)]
    assumed = _write(tmp_path/"assumed.glb", header, binary)
    window = Window()
    window.show()
    try:
        window.load_path(str(linear))
        _idle(app, window)
        assert "nearest-only audit" in window.report.toPlainText()
        QTest.mouseClick(window.analyze_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        assert not window.export_button.isEnabled()
        assert "Совпадение цветов" not in window.summary.text()
        assert "фильтр цвета GLB не поддерживается" in window.summary.text()

        window.load_path(str(assumed))
        _idle(app, window)
        QTest.mouseClick(window.analyze_button, Qt.MouseButton.LeftButton)
        _idle(app, window)
        assert window.export_button.isEnabled(), window.report.toPlainText()
        assert "Совпадение цветов (прибл.)" in window.summary.text()
        assert "assumes nearest" in window.report.toPlainText()
    finally:
        _idle(app, window)
        window.close()


@pytest.mark.parametrize("filename", ["existing", "existing.zip"])
def test_desktop_warns_before_exporting_to_existing_zip(tmp_path, monkeypatch, filename):
    from types import SimpleNamespace
    from PySide6.QtWidgets import QMessageBox

    app = QApplication.instance() or QApplication([])
    target = tmp_path / "existing.zip"
    target.write_bytes(b"existing contents")
    warnings = []
    save_options = []
    exports = []

    def choose_path(*args, **kwargs):
        save_options.append(kwargs.get("options", QFileDialog.Option(0)))
        return str(tmp_path / filename), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", choose_path)
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, message: warnings.append(message))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    window = Window()
    try:
        window.result = SimpleNamespace(parts=[object()], report={"status": "accepted"})
        monkeypatch.setattr(window, "export_path", exports.append)
        window.export()
        assert not exports
        assert len(warnings) == 1 and target.name in warnings[0]
        assert save_options[0] & QFileDialog.Option.DontConfirmOverwrite
        assert target.read_bytes() == b"existing contents"
    finally:
        window.close()
        app.processEvents()
