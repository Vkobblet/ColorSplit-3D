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


def test_alpha_notice_remains_visible_through_export(tmp_path):
    import json
    import struct

    from colorsplit.gltf_alpha import BLEND_WARNING, MASK_WARNING

    app = QApplication.instance() or QApplication([])
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks" / "controls.py"))
    controls["generate"](tmp_path)
    opaque = tmp_path / "control__stacked-two.glb"
    raw = opaque.read_bytes()
    length, = struct.unpack_from("<I", raw, 12)
    doc = json.loads(raw[20:20+length])
    doc["materials"][0].update(alphaMode="MASK", alphaCutoff=.8)
    doc["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"][3] = .25
    doc["materials"][1].update(alphaMode="BLEND")
    replacement = json.dumps(doc).encode()
    replacement += b" " * (-len(replacement) % 4)
    chunk = raw[20+length:]
    alpha = tmp_path / "two-alpha-modes.glb"
    alpha.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 20+len(replacement)+len(chunk),
                                  len(replacement), 0x4E4F534A) + replacement + chunk)
    window = Window()
    window.show()
    try:
        assert window.alpha_notice.isHidden()
        window.load_path(str(alpha))
        _idle(app, window)
        assert window.alpha_notice.isVisible(), window.report.toPlainText()
        text = window.alpha_notice.text()
        assert "Непрозрачность маски не подтверждена." in text
        assert "Полупрозрачность не воспроизводится." in text
        assert "Оценка цвета не учитывает прозрачность." in text
        for gap in (0.25, 0.35):
            window.gap.setValue(gap)
            assert window.alpha_notice.text() == text
            QTest.mouseClick(window.analyze_button, Qt.MouseButton.LeftButton)
            _idle(app, window)
            assert window.export_button.isEnabled(), window.report.toPlainText()
            assert window.alpha_notice.isVisible()
            assert window.alpha_notice.text() == text
            target = tmp_path / f"export-{gap}.zip"
            window.export_path(str(target))
            _idle(app, window)
            assert window.summary.text().startswith("Сохранено:")
            assert window.alpha_notice.isVisible()
            with zipfile.ZipFile(target) as bundle:
                assert bundle.testzip() is None
                report = json.loads(bundle.read("report.json"))
                assert set(report["warnings"]) >= {MASK_WARNING, BLEND_WARNING}
                assert report["status"] == "accepted"
        window.load_path(str(opaque))
        _idle(app, window)
        assert window.alpha_notice.isHidden()
        assert not window.alpha_notice.text()
    finally:
        _idle(app, window)
        window.close()
