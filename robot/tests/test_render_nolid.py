import numpy as np

from robot import render
from robot.world import Body, World

SPEC = {
    "parts": [
        {"id": "tub"}, {"id": "top_panel"}, {"id": "hatch", "tags": ["cover"]}, {"id": "bat_lid"},
        {"id": "esc_cap", "role": "lid"}, {"id": "base_panel"}, {"id": "side_l", "name": "Side armor"},
    ],
    "fasteners": [
        {"id": "bolt_t0", "through": ["top_panel"], "threads_into": "insert_t0"},
        {"id": "bolt_h0", "through": ["tub"], "threads_into": "hatch"},
        {"id": "bolt_b0", "through": ["base_panel", "tub"], "threads_into": "insert_b0"},
    ],
}


def test_lid_ids_cover_every_lid_part_and_its_bolts():
    assert render.lid_ids(SPEC) == {"top_panel", "hatch", "bat_lid", "esc_cap", "bolt_t0", "bolt_h0"}


def test_nolid_world_leaves_out_every_lid_or_cover():
    ids = [p["id"] for p in SPEC["parts"]] + [f["id"] for f in SPEC["fasteners"]]
    w = World([Body(i, "structure", None, np.eye(4), None, n, False) for n, i in enumerate(ids)], {})
    kept = {b.id for b in render.without_lid(w, SPEC).bodies}
    assert kept == {"tub", "base_panel", "side_l", "bolt_b0"}
    tagged = {p["id"] for p in SPEC["parts"] if any(k in str(p.get(f, "")).lower() for f in ("id", "role", "tags") for k in ("lid", "cover"))}
    assert tagged and not tagged & kept


def test_revron_spec_nolid_drops_top_panel_and_bolts():
    import json
    from pathlib import Path

    p = Path(__file__).resolve().parents[2] / "robots/revron/spec.json"
    if not p.exists():
        return
    d = render.lid_ids(json.loads(p.read_text()))
    assert "top_panel" in d and {"bolt_t0", "bolt_t1", "bolt_t2", "bolt_t3"} <= d


def test_material_palette_light_and_distinct():
    spec = {"parts": [{"id": "tub", "kind": "structure", "material": "pla_st"},
                      {"id": "side_l", "kind": "armor", "material": "tpu"},
                      {"id": "fork_l", "kind": "fork", "material": "titanium"}],
            "fasteners": [{"id": "bolt_b0"}]}
    ids = ["tub", "side_l", "fork_l", "bolt_b0"]
    w = World([Body(i, "x", None, np.eye(4), [20, 20, 20], n, False) for n, i in enumerate(ids)], {})
    c = {b.id: tuple(b.color) for b in render.material_palette(w, spec).bodies}
    assert len(set(c.values())) == 4
    assert c["side_l"][0] > 200 and c["side_l"][2] < 100  # TPU orange
    assert min(c["fork_l"]) > 180 and min(c["bolt_b0"]) > 160  # metal silver
    assert 60 < sum(c["tub"]) / 3 < 120  # tub dark grey, not black


def test_section_z_keeps_below_height():
    v = render.with_section_z(render.named("top"), 17.0)
    n, h = v.section
    assert tuple(n) == (0.0, 0.0, 1.0) and h == 17.0 and v.name == "top_z17"


def test_clear_ids_from_label_flag_and_reference():
    raw = {"parts": [{"id": "lid", "label": "1 mm clear polycarbonate lid"}, {"id": "frame", "label": "frame under the clear lid"},
                     {"id": "post", "label": "post with 2 mm clearance"}, {"id": "win", "clear": True},
                     {"id": "tape", "label": "clear tape", "clear": False}]}
    assert render.clear_ids(raw) == {"lid", "win"}
    assert render.clear_ids(raw, {"clear": ["post"], "see_through": {"a.webp": ["frame"]}}) == {"lid", "win", "post", "frame"}


def test_default_palette_is_the_real_colours_for_a_photo_copy():
    assert render.default_palette({}, {}) == "material"
    assert render.default_palette({}, {"photos": ["a.webp"]}) == "spec"


def test_clear_part_shows_what_is_behind_it():
    import trimesh

    class B:
        def __init__(self, id, z, color):
            self.id, self.color, self.M = id, color, np.eye(4)
            self.mesh = trimesh.creation.box((10, 10, 1), trimesh.transformations.translation_matrix((0, 0, z)))

    class W:
        bodies = [B("floor", 0, [200, 0, 0]), B("lid", 5, [240, 240, 240])]

        def bounds(self):
            return np.array([-5.0, -5, -1]), np.array([5.0, 5, 6])

    view = render.named("top", 200)
    solid = render.render_array(W(), view)
    w = W()
    w.clear = {"lid"}
    seen = render.render_array(w, view)
    mid = tuple(s // 2 for s in solid.shape[:2])
    assert solid[mid][1] > 150  # the white lid hides the red floor
    assert seen[mid][0] > seen[mid][1] + 30  # red shows through the clear lid
