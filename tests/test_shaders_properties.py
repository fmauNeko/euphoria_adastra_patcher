from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Final

import pytest

from patcher.engine import apply
from patcher.manifest import load_manifest


PACK: Final = Path("ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3")
SHADERS_PROPERTIES: Final = Path("shaders/shaders.properties")
INVENTORY_PATH: Final = Path("patches/directive_inventory.json")
MANIFEST_PATH: Final = Path("patches/manifest.toml")
ADASTRA_WORLDS: Final = (
    "world_moon",
    "world_mars",
    "world_venus",
    "world_mercury",
    "world_glacio",
    "world_orbit",
)
INVENTORY_FIELDS: Final = frozenset(
    {"line", "directive", "program", "world", "enclosing_condition", "action_taken"},
)
WORLD_DIRECTIVE: Final = re.compile(
    r"^\s*(program\.(world[^/]+)/([^./\s]+)\.enabled=(?:true|false))\s*$",
)
CONDITION_OPEN: Final = re.compile(r"^\s*#(?:if|ifdef|ifndef)\b")
CONDITION_BRANCH: Final = re.compile(r"^\s*#(?:elif|else)\b")
CONDITION_CLOSE: Final = re.compile(r"^\s*#endif\b")


@dataclass(frozen=True, slots=True)
class InventoryEntry:
    line: int
    directive: str
    program: str
    world: str
    enclosing_condition: str
    action_taken: str


@dataclass(frozen=True, slots=True)
class ScopeFrame:
    opening_line: int
    branch_index: int
    condition: str


@dataclass(frozen=True, slots=True)
class Directive:
    line: int
    directive: str
    program: str
    world: str
    scope: tuple[tuple[int, int], ...]
    enclosing_condition: str | None


def _load_inventory() -> tuple[InventoryEntry, ...]:
    raw = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    assert isinstance(raw, list)
    entries: list[InventoryEntry] = []
    for item in raw:
        assert isinstance(item, dict)
        assert set(item) == INVENTORY_FIELDS
        line = item["line"]
        directive = item["directive"]
        program = item["program"]
        world = item["world"]
        enclosing_condition = item["enclosing_condition"]
        action_taken = item["action_taken"]
        assert isinstance(line, int)
        assert isinstance(directive, str)
        assert isinstance(program, str)
        assert isinstance(world, str)
        assert isinstance(enclosing_condition, str)
        assert isinstance(action_taken, str)
        entries.append(
            InventoryEntry(
                line,
                directive,
                program,
                world,
                enclosing_condition,
                action_taken,
            ),
        )
    return tuple(entries)


def _parse_directives(source: str) -> tuple[Directive, ...]:
    frames: list[ScopeFrame] = []
    directives: list[Directive] = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        if CONDITION_OPEN.match(line):
            frames.append(ScopeFrame(line_number, 0, line.strip()))
            continue
        if CONDITION_BRANCH.match(line):
            assert frames
            current = frames[-1]
            frames[-1] = ScopeFrame(
                current.opening_line,
                current.branch_index + 1,
                current.condition,
            )
            continue
        if CONDITION_CLOSE.match(line):
            assert frames
            frames.pop()
            continue
        match = WORLD_DIRECTIVE.fullmatch(line)
        if match is None:
            continue
        directives.append(
            Directive(
                line_number,
                match.group(1),
                match.group(3),
                match.group(2),
                tuple((frame.opening_line, frame.branch_index) for frame in frames),
                frames[-1].condition if frames else None,
            ),
        )
    assert not frames
    return tuple(directives)


@pytest.fixture
def applied_directives(tmp_path: Path) -> tuple[Directive, ...]:
    output = tmp_path / "patched-pack"
    apply(PACK, load_manifest(MANIFEST_PATH), output)
    source = (output / SHADERS_PROPERTIES).read_text(encoding="utf-8")
    return _parse_directives(source)


def test_inventory_matches_fresh_indentation_aware_pristine_scan() -> None:
    # Given
    inventory = _load_inventory()

    # When
    pristine = _parse_directives((PACK / SHADERS_PROPERTIES).read_text(encoding="utf-8"))

    # Then
    assert [
        (entry.line, entry.directive, entry.program, entry.world, entry.enclosing_condition)
        for entry in inventory
    ] == [
        (entry.line, entry.directive, entry.program, entry.world, entry.enclosing_condition)
        for entry in pristine
    ]


def test_non_prepare_world0_blocks_have_exact_counterparts(
    applied_directives: tuple[Directive, ...],
) -> None:
    # Given
    conditional_programs = {
        entry.program
        for entry in _load_inventory()
        if entry.world == "world0" and entry.program != "prepare"
    }

    # When
    anchors_by_program = {
        program: [
            entry
            for entry in applied_directives
            if entry.world == "world0" and entry.program == program
        ]
        for program in conditional_programs
    }

    # Then
    for program, anchors in anchors_by_program.items():
        assert len(anchors) == 1
        counterparts = Counter(
            entry.world
            for entry in applied_directives
            if entry.scope == anchors[0].scope
            and entry.program == program
            and entry.world in ADASTRA_WORLDS
        )
        assert counterparts == Counter(ADASTRA_WORLDS)


def test_prepare_counterparts_are_exactly_the_unconditional_world_set(
    applied_directives: tuple[Directive, ...],
) -> None:
    # Given
    expected = Counter(ADASTRA_WORLDS)

    # When
    counterparts = [
        entry
        for entry in applied_directives
        if entry.program == "prepare" and entry.world in ADASTRA_WORLDS
    ]

    # Then
    assert Counter(entry.world for entry in counterparts) == expected
    assert all(not entry.scope for entry in counterparts)


def test_pristine_directives_remain_unaltered(
    applied_directives: tuple[Directive, ...],
) -> None:
    # Given
    pristine = Counter(entry.directive for entry in _load_inventory())

    # When
    output = Counter(entry.directive for entry in applied_directives)

    # Then
    assert output & pristine == pristine


def test_world_directive_total_is_derived_from_inventory(
    applied_directives: tuple[Directive, ...],
) -> None:
    # Given
    inventory = _load_inventory()
    conditional_anchors = sum(
        entry.world == "world0" and entry.program != "prepare" for entry in inventory
    )
    unconditional_prepare_groups = sum(
        entry.world == "world0" and entry.program == "prepare" for entry in inventory
    )
    added_counterparts = (
        conditional_anchors + unconditional_prepare_groups
    ) * len(ADASTRA_WORLDS)

    # When
    output_count = len(applied_directives)

    # Then
    assert output_count == len(inventory) + added_counterparts
