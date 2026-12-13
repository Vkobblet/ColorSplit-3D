# План печати без AMS/CFS / Single-spool print plan

From this source checkout, install ColorSplit and pass the ZIP exported by
the app (including an existing beta.1 ZIP), not the downloaded Windows
program archive. The command can be run on either system with Python:

```sh
python -m pip install .
python -m colorsplit print-plan ./bundle.zip
python -m colorsplit print-plan ./bundle.zip --json
```

Команда выводит пары «файл детали → примерный цвет катушки». В примере
розовый корпус `print/01-base.stl` и синяя верхушка
`print/02-upper.stl` идут в отдельные задания. Если экспортёр заменил
STL на индексированный 3MF, план укажет отдельный файл
`print/02-upper.3mf`. Это не `assembly.3mf`: сборочный файл нужен для
сверки расположения деталей и цветов.

Перед заданиями для самой модели план показывает пробник, если в архиве
есть стандартная пара: `fit-coupon/01.stl` (штифт) и
`fit-coupon/02.stl` (гнездо). Печатайте его тем же пластиком и профилем.
Зазор «на сторону» указан по отчёту, а не измерен по напечатанной
детали: 0,25 мм на сторону соответствует разнице диаметров 0,50 мм.
Если пробника нет или пара неполная, план прямо об этом говорит; список
файлов самой модели сохраняется.

The JSON output lists actual files, spool RGB hints, payload SHA-256,
and the references for the assembly guide and fit coupon. The structured
coupon block includes roles, payload digests, and separate nominal
radial/axial gaps when known; `null` does not mean zero clearance. It
rejects
refused reports, wrong/duplicate names, missing or ambiguous files and
an assembly mistakenly substituted for a printable indexed part. It
does not extract, modify or re-export the bundle. This is a consistency
check, not independent geometry validation or a slicer profile.
Preview supports and thin sections in the slicer, confirm the physical
spool, and print the fit coupon before assembling. No printer
connection, slicing or hardware test is part of this command.

### Как читать оценку цвета

Для совместимых отчётов беты план подписывает процент как совпадение
**по выборке цветов граней**, а не как долю сохранённой текстуры. Если
в отчёте указана выборка только в центрах треугольников или проблемы
загрузки текстуры, предупреждение появляется до списка печати.
При отсутствии сведений JSON показывает `not_reported`, а не «проверено».
Блок `color_check` описывает исходный отчёт: команда не открывает исходную
модель и не проводит независимую проверку её цветов. См. тестовую
[полосу, потерянную при оценке 100%](https://github.com/Vkobblet/ColorSplit-3D/issues/32).

The optional plan command is development code in this branch. In a new
portable build from this branch the analogous command is
`ColorSplit-3D.exe print-plan bundle.zip`. The previously published
beta.1 Windows EXE is unchanged and does not have this command.
