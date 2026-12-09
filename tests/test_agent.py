import copy

import pytest
from PIL import Image

from app.main import build_message
from app.renderer import H, W, compute_layers, render_post
from app.sample import SAMPLE_POST
from app.schema import validate_post
from app.strategist import pick_topic


def test_sample_validates():
    validate_post(copy.deepcopy(SAMPLE_POST))


def test_validation_rejects_bad_edge():
    bad = copy.deepcopy(SAMPLE_POST)
    bad["slides"][2]["edges"].append({"from": "c", "to": "zzz"})
    with pytest.raises(ValueError):
        validate_post(bad)


def test_render_creates_correct_images(tmp_path):
    paths = render_post(SAMPLE_POST, tmp_path, "Brand", "@handle")
    assert len(paths) == len(SAMPLE_POST["slides"])
    for p in paths:
        assert Image.open(p).size == (W, H)


def test_layers_handle_cycles_and_branches():
    edges = [{"from": "a", "to": "b"}, {"from": "b", "to": "c"}, {"from": "c", "to": "a"},
             {"from": "b", "to": "d"}]
    layers = compute_layers(["a", "b", "c", "d"], edges)
    assert layers[0] == ["a"] and layers[1] == ["b"]
    assert sorted(layers[2]) == ["c", "d"]


def test_message_includes_review_notes():
    post = dict(SAMPLE_POST, review_notes=["Fixed a definition"])
    assert "Fixed a definition" in build_message(post)


def test_topic_rotation_is_deterministic():
    from datetime import date
    assert pick_topic(date(2026, 3, 1)) == pick_topic(date(2026, 3, 1))
