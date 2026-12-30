"""Desktop entry point: python -m colorsplit.gui."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, Qt, QThread, Signal, Slot
from PySide6.QtGui import QColor, QFont, QPainter, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

_REFUSALS = {
    "texture_sampling_unavailable": "Не удалось проверить цвета текстуры для этого материала. Экспорт остановлен.",
    "no_source_colors": "В модели нет поддерживаемых данных о цветах.",
    "monochrome_source": "Обнаружен только один значимый цвет.",
    "single_volume_required": "Сетка не образует один замкнутый объём.",
    "repair_grid_limit": "Модель слишком велика для выбранного режима ремонта.",
    "repair_empty": "Ремонт не создал пригодную сетку.",
    "repair_not_single_solid": "После ремонта не получился один замкнутый объём.",
    "shape_measurement_unavailable": "Не удалось проверить соответствие подготовленной сетки исходной форме.",
    "shape_error_threshold": "Ремонт слишком сильно изменил исходную форму.",
    "color_threshold": "Ни один прямой разрез не сохранил достаточно цветов.",
    "no_assemblable_cut": "Подходящего разреза со штифтом не найдено.",
}


class MeshPreview(QWidget):
    """CPU orthographic painter. Large meshes show a sampled preview only."""

    FACE_LIMIT = 7_500

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(320, 270)
        self.setMouseTracking(True)
        self._layers: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
        self._center = np.zeros(3)
        self._span = 1.0
        self._zoom = 1.0
        self._yaw = math.radians(-38)
        self._pitch = math.radians(-25)
        self._start = None
        self._explosion = 0.0
        self._sampled = False

    def display(self, meshes: list[tuple[object, object]]) -> None:
        self._layers = []
        bounds = []
        self._sampled = False
        quota = max(1, self.FACE_LIMIT // max(1, len(meshes)))
        for mesh, colors in meshes:
            vertices = np.asarray(mesh.vertices, dtype=float)
            faces = np.asarray(mesh.faces)
            if vertices.size == 0 or faces.size == 0:
                continue
            bounds.append(np.asarray(mesh.bounds))
            rgb = np.asarray(colors if colors is not None else (143, 174, 202))
            if rgb.shape != (len(faces), 3):
                rgb = rgb if rgb.shape == (3,) else np.array((143, 174, 202))
                rgb = np.broadcast_to(rgb, (len(faces), 3))
            if len(faces) > quota:
                self._sampled = True
                take = np.arange(quota, dtype=np.int64) * len(faces) // quota
                faces = faces[take]
                rgb = rgb[take]
            center = np.asarray(mesh.bounds, dtype=float).mean(axis=0)
            self._layers.append((vertices[faces], rgb, center))
        if bounds:
            boxes = np.asarray(bounds)
            lo, hi = boxes[:, 0].min(axis=0), boxes[:, 1].max(axis=0)
            self._center = (lo + hi) / 2
            self._span = max(float(np.linalg.norm(hi - lo)), 1e-8)
        self._zoom = 1.0
        self.update()

    def explode(self, value: int) -> None:
        self._explosion = value / 100
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._start = None
        self.unsetCursor()
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._start is None:
            return
        delta = event.position() - self._start
        self._start = event.position()
        self._yaw += delta.x() * 0.009
        self._pitch = min(1.45, max(-1.45, self._pitch + delta.y() * 0.009))
        self.update()

    def wheelEvent(self, event) -> None:
        self._zoom = min(4.0, max(0.35, self._zoom * 1.0015 ** event.angleDelta().y()))
        event.accept()
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#192431"))
        if not self._layers:
            p.setPen(QColor("#cddcec"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Здесь появится трёхмерная модель")
            return

        angle, elevation = self._yaw, self._pitch
        ca, sa = math.cos(angle), math.sin(angle)
        cp, sp = math.cos(elevation), math.sin(elevation)
        # Z is the model's vertical axis in the neutral preview.
        matrix = np.array([[ca, sa, 0], [sp * sa, -sp * ca, cp], [cp * sa, -cp * ca, -sp]])
        triangles, rgb = [], []
        for verts, color, center in self._layers:
            shift = (center - self._center) * (1.7 * self._explosion)
            triangles.append((verts - self._center + shift) @ matrix.T)
            rgb.append(color)
        tri = np.concatenate(triangles)
        color = np.concatenate(rgb)
        color = np.where(np.any(color < 0, axis=1)[:, None], (143, 174, 202), color)
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        denom = np.maximum(1e-30, np.linalg.norm(normals, axis=1))
        shade = 0.47 + 0.52 * np.abs(np.clip(normals @ np.array((0.2, 0.35, 0.915)) / denom, -1, 1))
        color = np.clip(color * shade[:, None], 0, 255).astype(np.int32)
        scale = min(self.width(), self.height()) * self._zoom * 0.92 / (self._span * (1 + self._explosion * 0.4))
        x = self.width() / 2 + scale * tri[:, :, 0]
        y = self.height() / 2 - scale * tri[:, :, 1]
        p.setPen(Qt.PenStyle.NoPen)
        for i in np.argsort(tri[:, :, 2].mean(axis=1)):
            p.setBrush(QColor(*map(int, color[i])))
            p.drawPolygon(QPolygonF([QPointF(x[i, j], y[i, j]) for j in range(3)]))
        p.setPen(QColor("#adbdcf"))
        p.drawText(14, self.height() - 13, "Мышь: вращение · колесо: масштаб" + (" · упрощённый предпросмотр" if self._sampled else ""))


class _Worker(QThread):
    succeeded = Signal(str, object)
    failed = Signal(str, str)

    def __init__(self, mode: str, action) -> None:
        super().__init__()
        self.mode = mode
        self.action = action

    def run(self) -> None:
        try:
            self.succeeded.emit(self.mode, self.action())
        except Exception as exc:
            self.failed.emit(self.mode, str(exc) or exc.__class__.__name__)


class Window(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ColorSplit 3D")
        self.resize(1120, 740)
        self.model = None
        self.result = None
        self.work: _Worker | None = None
        self._showing_parts = False

        title = QLabel("ColorSplit 3D")
        title.setFont(QFont("Sans Serif", 22, QFont.Weight.Bold))
        subtitle = QLabel("Подготовка одноцветных деталей для печати без AMS")
        self.file_label = QLabel("Файл не выбран")
        self.file_label.setWordWrap(True)
        self.open_button = QPushButton("Открыть модель…")
        self.open_button.clicked.connect(self.open_model)
        self.analyze_button = QPushButton("Разделить и проверить")
        self.analyze_button.clicked.connect(self.analyze)
        self.export_button = QPushButton("Сохранить ZIP…")
        self.export_button.clicked.connect(self.export)

        self.gap = self._spin(0.10, 0.40, 0.25, 0.05, " мм")
        self.nozzle = QComboBox()
        self.nozzle.addItem("0,2 мм", 0.2)
        self.nozzle.addItem("0,4 мм", 0.4)
        self.nozzle.setCurrentIndex(1)
        self.size = self._spin(15.00, 250.00, 65.00, 1.00, " мм")
        self.colors = QSpinBox()
        self.colors.setRange(2, 15)
        self.colors.setValue(2)
        self.colors.setToolTip("Число цветов анализа. Текущая стратегия создаёт максимум две детали.")
        self.agreement = self._spin(50.0, 100.0, 95.0, 1.00, " %")
        self.agreement.setDecimals(1)
        self.repair = QCheckBox("Пробовать исправить сетку")
        self.repair.setToolTip("Ремонт может изменить геометрию. Сравните результат с исходником.")
        self.parameter_controls = [self.gap, self.nozzle, self.size, self.colors, self.agreement, self.repair]
        for control in (self.gap, self.size, self.colors, self.agreement):
            control.valueChanged.connect(self.invalidate_result)
        self.nozzle.currentIndexChanged.connect(self.invalidate_result)
        self.repair.toggled.connect(self.invalidate_result)

        options = QGroupBox("Параметры")
        form = QFormLayout(options)
        form.addRow("Зазор на сторону", self.gap)
        form.addRow("Сопло", self.nozzle)
        form.addRow("Максимальный размер", self.size)
        form.addRow("Цветов для анализа", self.colors)
        form.addRow("Минимум совпадения", self.agreement)
        form.addRow(self.repair)

        self.preview = MeshPreview()
        self.source_btn = QPushButton("Исходник")
        self.parts_btn = QPushButton("Детали")
        self.source_btn.clicked.connect(self.show_source)
        self.parts_btn.clicked.connect(self.show_parts)
        self.explode_slider = QSlider(Qt.Orientation.Horizontal)
        self.explode_slider.valueChanged.connect(self.preview.explode)
        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setPlaceholderText("Результаты проверки и предупреждения")
        self.report.setMinimumHeight(155)
        self.summary = QLabel("Откройте STL, OBJ, PLY, GLB или 3MF и проверьте модель.")
        self.summary.setWordWrap(True)

        controls = QWidget()
        controls.setMaximumWidth(360)
        layout = QVBoxLayout(controls)
        for child in (self.file_label, self.open_button, options, self.analyze_button, self.export_button, self.summary):
            layout.addWidget(child)
        layout.addStretch()

        view = QWidget()
        view_layout = QVBoxLayout(view)
        modes = QHBoxLayout()
        modes.addWidget(self.source_btn)
        modes.addWidget(self.parts_btn)
        modes.addStretch()
        modes.addWidget(QLabel("Разнос"))
        modes.addWidget(self.explode_slider)
        view_layout.addLayout(modes)
        view_layout.addWidget(self.preview, 1)
        view_layout.addWidget(self.report)

        main = QWidget()
        outer = QVBoxLayout(main)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.addWidget(title)
        outer.addWidget(subtitle)
        columns = QSplitter()
        columns.addWidget(controls)
        columns.addWidget(view)
        columns.setStretchFactor(1, 1)
        outer.addWidget(columns, 1)
        self.setCentralWidget(main)
        self.setStyleSheet(
            "QMainWindow {background: #f0f3f8;} "
            "QGroupBox {font-weight: 600; margin-top: 9px; padding-top: 6px;} "
            "QPushButton {padding: 7px 10px;} QPlainTextEdit {background: #ffffff;} "
        )
        self.set_controls()

    def _spin(self, low, high, value, step, suffix):
        box = QDoubleSpinBox()
        box.setRange(low, high)
        box.setValue(value)
        box.setSingleStep(step)
        box.setSuffix(suffix)
        return box

    def set_controls(self) -> None:
        idle = self.work is None
        has_model = self.model is not None
        parts = bool(self.result is not None and self.result.parts)
        self.open_button.setEnabled(idle)
        self.analyze_button.setEnabled(idle and has_model)
        approved = parts and not self._blocked(self.result.report)
        self.export_button.setEnabled(idle and approved)
        self.source_btn.setEnabled(has_model)
        self.parts_btn.setEnabled(parts)
        self.explode_slider.setEnabled(parts and self._showing_parts)
        for control in self.parameter_controls:
            control.setEnabled(idle)

    @staticmethod
    def _blocked(report: dict) -> bool:
        # The engine is authoritative about whether an export is safe.
        return report.get("exportable") is False or str(report.get("status", "")).lower() in {
            "refused", "rejected", "error", "blocked", "failed", "unsupported",
        }

    def start(self, mode, action) -> None:
        if self.work is not None:
            return
        self.work = _Worker(mode, action)
        self.work.succeeded.connect(self.on_success, Qt.ConnectionType.QueuedConnection)
        self.work.failed.connect(self.on_failure, Qt.ConnectionType.QueuedConnection)
        self.work.finished.connect(self.on_finished, Qt.ConnectionType.QueuedConnection)
        self.set_controls()
        self.work.start()

    def open_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть модель", "", "3D модели (*.stl *.obj *.ply *.glb *.gltf *.3mf);;Все файлы (*)"
        )
        if path:
            self.load_path(path)

    def load_path(self, path: str) -> None:
        from .io import load_model

        self.start("load", lambda: (path, load_model(path)))
        self.summary.setText("Загружаю модель…")

    def invalidate_result(self, *_):
        if self.result is not None:
            self.result = None
            self.report.clear()
            self.summary.setText("Параметры изменились. Запустите проверку снова.")
            self.show_source()
            self.set_controls()

    def analyze(self) -> None:
        from .engine import Config, split

        if self.model is None:
            return
        model = self.model
        config = Config(
            gap_mm=self.gap.value(),
            nozzle_mm=float(self.nozzle.currentData()),
            target_mm=self.size.value(),
            max_colors=self.colors.value(),
            min_agreement=self.agreement.value() / 100,
            repair=self.repair.isChecked(),
        )
        self.start("split", lambda: split(model, config))
        self.summary.setText("Разделяю модель и проверяю геометрию…")

    def export(self) -> None:
        result = self.result
        if result is None or not result.parts or self._blocked(result.report):
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить комплект", "ColorSplit-3D.zip", "ZIP (*.zip)")
        if path:
            path = Path(path)
            resolved = path if path.suffix.lower() == ".zip" else path.with_suffix(".zip")
            if resolved != path and resolved.exists():
                answer = QMessageBox.question(
                    self,
                    "Заменить ZIP?",
                    f"Файл {resolved.name} уже существует. Заменить его?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
            self.export_path(str(resolved))

    def export_path(self, path: str) -> None:
        from .export import write_bundle

        result = self.result
        if result is None or not result.parts or self._blocked(result.report):
            return
        output = Path(path)
        if output.suffix.lower() != ".zip":
            output = output.with_suffix(".zip")

        def action():
            write_bundle(result, output)
            return str(output)

        self.start("export", action)
        self.summary.setText("Сохраняю ZIP…")

    def show_source(self) -> None:
        if self.model is not None:
            self._showing_parts = False
            self.explode_slider.setValue(0)
            self.preview.display([(self.model.mesh, self.model.face_rgb)])
            self.set_controls()

    def show_parts(self) -> None:
        if self.result is not None and self.result.parts:
            self._showing_parts = True
            self.preview.display([(part.mesh, part.color) for part in self.result.parts])
            self.set_controls()

    @Slot(str, object)
    def on_success(self, mode: str, data):
        if mode == "load":
            path, self.model = data
            self.result = None
            self.file_label.setText(Path(path).name)
            self.file_label.setToolTip(path)
            self.report.clear()
            warnings = getattr(self.model, "warnings", ())
            if warnings:
                self.report.setPlainText("\n".join(map(str, warnings)))
            mesh = self.model.mesh
            self.summary.setText(
                f"Загружено: {len(mesh.faces):,} треугольников. "
                + ("Цвета найдены." if self.model.face_rgb is not None else "Данные о цветах не найдены.")
            )
            self.show_source()
        elif mode == "split":
            self.result = data
            report = data.report
            self.report.setPlainText(json.dumps(report, ensure_ascii=False, indent=2, default=str))
            warnings = report.get("warnings") or []
            if isinstance(warnings, (str, dict)):
                warnings = [warnings]
            warning_text = f" Предупреждений: {len(warnings)}." if warnings else ""
            if data.parts:
                self.show_parts()
            else:
                self.show_source()
            lost = report.get("lost_color_region")
            refusal = _REFUSALS.get(report.get("reason"), "Комплект не сформирован. Причина в отчёте.")
            if report.get("base_color_filter") == "unsupported":
                refusal = "Экспорт остановлен: фильтр цвета GLB не поддерживается."
            probe = report.get("texture_probe", {})
            if "source_rgb" in probe:
                color = "#{:02X}{:02X}{:02X}".format(*probe["source_rgb"])
                refusal = f"Разрез теряет цвет текстуры {color} внутри грани {probe['face']}."
            if lost:
                color = "#{:02X}{:02X}{:02X}".format(*lost["rgb"])
                refusal = f"Разрез теряет цвет {color} на участке площадью {lost['area_mm2']:.2f} мм²."
                if lost["below_nozzle_axial_span"]:
                    refusal += (f" Размер по {lost['axis']} {lost['axial_span_mm']:.2f} мм "
                                f"меньше диаметра сопла {report['nozzle_mm']} мм.")
            score = report.get("score")
            score_label = ("Совпадение цветов (прибл.)" if report.get("base_color_filter") == "nearest_assumed"
                           else "Совпадение цветов")
            score_text = f" {score_label}: {score:.1%}." if isinstance(score, (int, float)) else ""
            self.summary.setText(
                (
                    f"Деталей: {len(data.parts)}." + score_text + " Цифровая проверка не заменяет пробную печать."
                    if data.parts and not self._blocked(report)
                    else refusal
                )
                + warning_text
            )
        elif mode == "export":
            self.summary.setText(f"Сохранено: {data}")

    @Slot(str, str)
    def on_failure(self, mode: str, reason: str) -> None:
        self.summary.setText("Не удалось выполнить операцию. Подробности ниже.")
        self.report.setPlainText(f"{mode}: {reason}")
        if mode == "split":
            self.result = None
            self.show_source()

    @Slot()
    def on_finished(self) -> None:
        worker, self.work = self.work, None
        if worker is not None:
            worker.deleteLater()
        self.set_controls()

    def closeEvent(self, event) -> None:
        if self.work is not None and self.work.isRunning():
            QMessageBox.information(self, "Операция идёт", "Дождитесь окончания операции перед закрытием.")
            event.ignore()
        else:
            super().closeEvent(event)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) > 1 or (args and args[0] in {"-h", "--help"}):
        print("Usage: python -m colorsplit.gui [model-file]")
        return 2 if len(args) > 1 else 0
    app = QApplication([sys.argv[0]])
    window = Window()
    window.show()
    if args:
        window.load_path(args[0])
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
