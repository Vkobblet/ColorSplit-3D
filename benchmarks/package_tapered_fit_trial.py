"""Bundle only the three nominal coupon STLs whose slices were verified."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
PARTS = ("pin", "socket-flat-0.25", "socket-cone45-0.25")
RECORDS = ("tapered_fit_coupon_slice_results.csv", "tapered_fit_coupon_bambu_results.csv")
JOBS = {(p, n, s) for p in PARTS for n in ("0.2", "0.4")
        for s in (("False",) if p == "pin" else ("False", "True"))}
OBSERVATIONS = ("part,date,slicer,version,printer,nozzle_mm,layer_mm,filament,"
                "supports,fully_seated,play,visible_sag,notes\n"
                "socket-cone45-0.25,,,,,,,,,,,,\n"
                "socket-flat-0.25,,,,,,,,,,,,\n")


def package(staged, output):
    payload = {}
    reviewed = {}
    for filename in RECORDS:
        path = ROOT / filename
        with path.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        if (len(rows) != len(JOBS)
                or {(r["part"], r["nozzle_mm"], r["supports"]) for r in rows} != JOBS):
            raise ValueError(f"{filename}: unexpected comparison matrix")
        for row in rows:
            part, want = row["part"], row["supplied_input_sha256"]
            if row["status"] != "sliced_clean" or reviewed.setdefault(part, want) != want:
                raise ValueError(f"{filename}: a tested part changed or did not slice cleanly")
        payload["evidence/" + filename] = path.read_bytes()
    for part in PARTS:
        name = part + ".stl"
        data = (staged / name).read_bytes()
        if sha256(data).hexdigest() != reviewed[part]:
            raise ValueError(f"{name}: does not match the two slicers' verified source")
        payload["models/" + name] = data
    for name in ("START-RU.md", "START-EN.md"):
        payload[name] = (ROOT / "fit-trial" / name).read_bytes()
    payload["LICENSE.txt"] = (ROOT.parent / "LICENSE").read_bytes()
    payload["observations.csv"] = OBSERVATIONS.encode("utf-8")
    payload["SHA256SUMS.txt"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(payload.items())
    ).encode("ascii")
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, content in sorted(payload.items()):
            # Fixed metadata and no compression make the same inputs byte-reproducible.
            archive.writestr(ZipInfo(name), content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package(args.staged, args.output)


if __name__ == "__main__":
    main()
