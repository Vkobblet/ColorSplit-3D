import pytest
import trimesh as tr

from benchmarks.isolated_attachments import audit
from colorsplit.engine import _bool


@pytest.mark.parametrize("case,expected", [
    ("buried", None),
    ("exposed", "cap_not_buried"),
    ("no_single_host", "host_unavailable"),
    ("internal", "attachment_has_no_exterior"),
])
def test_isolated_attachment_diagnostic_checks_the_entire_join(case, expected):
    host = tr.creation.box([24, 24, 24])
    if case == "exposed":
        slot = tr.creation.box([1.4, 1.4, 26]).apply_translation([1.6, .25, 0])
        host = _bool("difference", host, slot)
    elif case == "no_single_host":
        host = tr.util.concatenate((host, host.copy().apply_translation([30, 0, 0])))
    center_z = 0 if case == "internal" else 13
    attachment = tr.creation.box([6, 6, 6]).apply_translation([0, 0, center_z])
    attachment.update_faces(attachment.face_normals[:, 2] > -.99)
    attachment.remove_unreferenced_vertices()
    source = tr.util.concatenate((host, attachment))
    report = audit(source, [len(host.faces)], size=float(source.extents.max()), sample_count=128)
    assert report["reason"] == expected
    assert report["print_files_exported"] is False
    if expected is None:
        assert report["hybrid"]["p95_mm"]["prepared_to_source"] == pytest.approx(0, abs=1e-5)
