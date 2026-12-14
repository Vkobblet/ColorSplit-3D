"""The unsupported reader stays closed; only the explanation changes."""
import json
import zipfile

import pytest

from colorsplit.cli import main
from colorsplit.import_errors import CrossFile3MFError
from colorsplit.io import load_model


def native_fixture(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", """
        <model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
            xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
            requiredextensions="p" unit="millimeter">
          <resources><object id="2" type="model"><components>
            <component objectid="1" p:path="/3D/Objects/object_1.model"/>
          </components></object></resources>
          <build><item objectid="2"/></build>
        </model>""")


def test_native_3mf_cli_has_recovery_hint_without_writing_zip(tmp_path, capsys):
    model = tmp_path / "slicer-project.3mf"
    output = tmp_path / "result.zip"
    native_fixture(model)
    with pytest.raises(CrossFile3MFError) as refusal:
        load_model(model)
    assert str(refusal.value) == "Cross-file 3MF components are unsupported"
    assert main(["split", str(model), "-o", str(output)]) == 1
    streams = capsys.readouterr()
    assert not streams.out
    report = json.loads(streams.err)
    assert report["status"] == "error"
    assert report["reason"] == str(refusal.value)
    assert "GLB" in report["hint"] and "will not recover the colors" in report["hint"]
    assert not output.exists()


def test_broken_non_native_file_does_not_get_a_native_hint(tmp_path, capsys):
    model = tmp_path / "broken.3mf"
    model.write_bytes(b"not an archive")
    assert main(["split", str(model), "-o", str(tmp_path / "out.zip")]) == 1
    report = json.loads(capsys.readouterr().err)
    assert report["status"] == "error"
    assert "hint" not in report


def test_native_3mf_desktop_explains_which_file_to_open(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtTest import QTest
    from colorsplit.gui import Window

    app = widgets.QApplication.instance() or widgets.QApplication([])
    model = tmp_path / "slicer-project.3mf"
    native_fixture(model)
    window = Window()
    try:
        window.load_path(str(model))
        for _ in range(250):
            app.processEvents()
            if window.work is None:
                break
            QTest.qWait(20)
        assert window.work is None
        text = window.report.toPlainText()
        assert "Откройте исходную модель" in text
        assert "GLB" in text and "STL не восстановит цвета" in text
        assert not window.analyze_button.isEnabled() and not window.export_button.isEnabled()
    finally:
        if window.work is not None:
            window.work.wait(10_000)
        window.close()


def test_failed_second_load_disables_stale_export_until_reanalysis(tmp_path, monkeypatch):
    import runpy
    import time
    from pathlib import Path

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtTest import QTest
    from colorsplit.gui import Window

    app = widgets.QApplication.instance() or widgets.QApplication([])
    fixture = Path(__file__).resolve().parents[1] / "benchmarks" / "controls.py"
    runpy.run_path(str(fixture))["generate"](tmp_path)
    good = tmp_path / "control__stacked-two.glb"
    bad = tmp_path / "slicer-project.3mf"
    output = tmp_path / "print.zip"
    native_fixture(bad)
    window = Window()
    window.size.setValue(36)

    def idle():
        end = time.monotonic() + 90
        while window.work is not None and time.monotonic() < end:
            app.processEvents()
            QTest.qWait(20)
        assert window.work is None
        app.processEvents()

    try:
        window.load_path(str(good))
        idle()
        window.analyze()
        idle()
        assert window.export_button.isEnabled() and window.result.report["status"] == "accepted"
        prior = window.model
        window.load_path(str(bad))
        idle()
        assert window.model is prior and window.file_label.text() == good.name
        assert "Показана предыдущая модель" in window.summary.text()
        assert "Откройте исходную модель" in window.report.toPlainText()
        assert window.result is None and not window.export_button.isEnabled()
        assert window.analyze_button.isEnabled() and not window.parts_btn.isEnabled()
        window.export_path(str(output))
        assert not output.exists()
        window.analyze()
        idle()
        assert window.export_button.isEnabled()
        window.export_path(str(output))
        idle()
        with zipfile.ZipFile(output) as bundle:
            assert bundle.testzip() is None
    finally:
        if window.work is not None:
            window.work.wait(10_000)
        window.close()
