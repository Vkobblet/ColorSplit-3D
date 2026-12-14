"""Known import refusals with recovery guidance for interactive and CLI use."""


class CrossFile3MFError(ValueError):
    """The build uses mesh components stored in separate package members."""

    hint = (
        "Open the original model before slicer placement, for example a GLB with "
        "its colors and intended part positions. A slicer project can move parts "
        "or change colors. Exporting it as STL will not recover the colors."
    )
    hint_ru = (
        "Откройте исходную модель до размещения в слайсере, например GLB "
        "с цветами и исходным положением деталей. Проект слайсера мог изменить "
        "положение или цвета. Экспорт в STL не восстановит цвета."
    )

    def __init__(self) -> None:
        super().__init__("Cross-file 3MF components are unsupported")
