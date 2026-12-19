"""Time bounded texel clipping on a GLB with an explicit nearest-repeat sampler."""
import argparse
import cProfile
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import time

from colorsplit.io import load_model
from colorsplit.texture_samples import _footprints, TextureAuditUnavailable


def count_footprints(model):
    count = 0
    digest = hashlib.sha256()
    reason = None
    try:
        for _, polygon, rgb, _ in _footprints(model, model.mesh):
            digest.update(polygon.astype("<f8", copy=False).tobytes())
            digest.update(rgb.astype("u1").tobytes())
            count += 1
    except TextureAuditUnavailable as error:
        reason = str(error)
    return {"footprints": count, "digest": digest.hexdigest(), "reason": reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path, help="Self-contained GLB")
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    raw = args.glb.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["samplers"] = [{"wrapS": 10497, "wrapT": 10497, "minFilter": 9728, "magFilter": 9728}]
    for texture in header["textures"]:
        texture["sampler"] = 0
    encoded = json.dumps(header, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    tail = raw[20+size:]

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "nearest-repeat.glb"
        path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 20+len(encoded)+len(tail),
                                     len(encoded), 0x4E4F534A) + encoded + tail)
        model = load_model(path)
        if not model.texture_spans:
            parser.error("No supported base-color texture spans")
        start = time.perf_counter()
        if args.profile:
            profiler = cProfile.Profile()
            result = profiler.runcall(count_footprints, model)
        else:
            result = count_footprints(model)
        elapsed = time.perf_counter() - start
        if args.profile:
            profiler.print_stats(sort="tottime")
        print(json.dumps(dict(result, seconds=elapsed, faces=len(model.mesh.faces),
                              input_sha256=hashlib.sha256(raw).hexdigest())))


if __name__ == "__main__":
    main()
