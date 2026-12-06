from __future__ import annotations

import pytest

from pv_synth.prompts import PACKS, UnknownPack, get_pack, render_prompt


def test_packs_are_not_empty() -> None:
    assert PACKS
    for name, items in PACKS.items():
        assert items, f"pack {name} is empty"


def test_every_class_has_required_fields() -> None:
    for name, items in PACKS.items():
        for item in items:
            assert item.key, f"{name}: empty key"
            assert item.prompt.strip(), f"{name}/{item.key}: empty prompt"
            assert item.negative.strip(), f"{name}/{item.key}: empty negative"
            assert "{" not in item.negative, f"{name}/{item.key}: negative has placeholder"


def test_unknown_pack_raises() -> None:
    with pytest.raises(UnknownPack):
        get_pack("does-not-exist")


def test_render_prompt_replaces_subject() -> None:
    assert render_prompt("a photo of {subject}") == "a photo of solar panel"


def test_render_prompt_leaves_other_braces_alone() -> None:
    assert render_prompt("weight (x:1.2) {subject}") == "weight (x:1.2) solar panel"
