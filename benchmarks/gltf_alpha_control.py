"""Generate original GLB alpha controls with identical geometry and base RGB."""
import argparse
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from format_parity_control import generate


CASES = (
    ("implicit_opaque", None, 1., None, "opaque"),
    ("opaque_zero", "OPAQUE", 0., None, "opaque"),
    ("mask_above", "MASK", .75, .5, "opaque"),
    ("mask_equal", "MASK", .5, .5, "opaque"),
    ("mask_below", "MASK", .25, None, "discarded"),
    ("mask_zero_cutoff", "MASK", 0., 0., "opaque"),
    ("blend_half", "BLEND", .5, None, "background_dependent"),
    ("blend_zero", "BLEND", 0., None, "discarded"),
)


def unpack(glb):
    magic, version, total, length, kind = struct.unpack_from("<4sIIII", glb)
    if (magic, version, total, kind) != (b"glTF", 2, len(glb), 0x4E4F534A):
        raise ValueError("expected glTF 2.0 binary fixture")
    return json.loads(glb[20:20+length]), glb[20+length:]


def variant(glb, mode, alpha, cutoff):
    document, binary_chunk = unpack(glb)
    red, = [m for m in document["materials"]
            if m["pbrMetallicRoughness"]["baseColorFactor"][:3] == [1, 0, 0]]
    red["pbrMetallicRoughness"]["baseColorFactor"][3] = alpha
    red.pop("alphaMode", None)
    red.pop("alphaCutoff", None)
    if mode is not None:
        red["alphaMode"] = mode
    if cutoff is not None:
        red["alphaCutoff"] = cutoff
    content = json.dumps(document, separators=(",", ":"), allow_nan=False).encode("utf-8")
    content += b" " * (-len(content) % 4)
    header = struct.pack("<4sIIII", b"glTF", 2, 20+len(content)+len(binary_chunk),
                         len(content), 0x4E4F534A)
    return header + content + binary_chunk


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        generate(Path(tmp))
        base = (Path(tmp) / "same.glb").read_bytes()
    for name, mode, alpha, cutoff, _ in CASES:
        (args.directory / (name + ".glb")).write_bytes(variant(base, mode, alpha, cutoff))


if __name__ == "__main__":
    main()
