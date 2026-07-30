from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

import pytest

from patcher.engine import OpError, apply, check
from patcher.manifest import (
    CreateFileOp,
    GenerateWorldFoldersOp,
    InsertAfterOp,
    Manifest,
    RemapDimensionPropertiesOp,
    ReplaceOnceOp,
)


FixturePack = Callable[[], Path]


def _standard_manifest() -> Manifest:
    return Manifest(
        (
            ReplaceOnceOp(
                "replace-fixture-value",
                "replace_once",
                "shaders/lib/fixture.glsl",
                "exercise replacement",
                "n/a",
                "const int fixture_dimension = 0;",
                "const int fixture_dimension = 7;",
            ),
            InsertAfterOp(
                "insert-preset-marker",
                "insert_after",
                "shaders/world0/composite.fsh",
                "exercise insertion",
                "n/a",
                "#define OVERWORLD",
                "#define ADASTRA_PRESET 1",
            ),
            CreateFileOp(
                "create-preset-file",
                "create_file",
                "shaders/lib/generated.glsl",
                "exercise file creation",
                "n/a",
                "#define GENERATED 1\n",
            ),
            GenerateWorldFoldersOp(
                "future-world-generation",
                "generate_world_folders",
                "shaders/world0",
                "reserve todo 5 dispatch",
                "n/a",
                {"world_moon": ["DIM_ADASTRA_MOON"]},
                "shaders/world0",
            ),
            RemapDimensionPropertiesOp(
                "future-dimension-remap",
                "remap_dimension_properties",
                "shaders/dimension.properties",
                "reserve todo 5 dispatch",
                "n/a",
                ["ad_astra:moon"],
                ["dimension.world_moon=ad_astra:moon"],
            ),
        ),
    )


def _replace_manifest(anchor: str, op_id: str = "replace-anchor") -> Manifest:
    return Manifest(
        (
            ReplaceOnceOp(
                op_id,
                "replace_once",
                "shaders/lib/fixture.glsl",
                "exercise exact anchor matching",
                "n/a",
                anchor,
                "const int replaced = 1;",
            ),
        ),
    )


def _tree_hashes(root: Path) -> tuple[tuple[str, str], ...]:
    return tuple(
        (path.relative_to(root).as_posix(), sha256(path.read_bytes()).hexdigest())
        for path in sorted(root.rglob("*"))
        if path.is_file()
    )


def test_apply_executes_operations_in_manifest_order(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    output = tmp_path / "Patched Pack + AdAstra"

    # When
    apply(pack, _standard_manifest(), output)

    # Then
    assert "fixture_dimension = 7" in (output / "shaders/lib/fixture.glsl").read_text()
    assert "#define OVERWORLD\n#define ADASTRA_PRESET 1" in (
        output / "shaders/world0/composite.fsh"
    ).read_text()
    assert (output / "shaders/lib/generated.glsl").read_bytes() == b"#define GENERATED 1\n"


def test_apply_rejects_ambiguous_anchor_with_op_id_and_count(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    target = pack / "shaders/lib/fixture.glsl"
    target.write_bytes(target.read_bytes() + b"#ifdef OVERWORLD\r\n")

    # When
    with pytest.raises(OpError) as error:
        apply(pack, _replace_manifest("#ifdef OVERWORLD", "ambiguous-anchor"), tmp_path / "out")

    # Then
    assert "ambiguous-anchor" in str(error.value)
    assert "2 times" in str(error.value)


def test_apply_rejects_missing_anchor_with_op_id_and_zero_count(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()

    # When
    with pytest.raises(OpError) as error:
        apply(pack, _replace_manifest("#define ABSENT", "missing-anchor"), tmp_path / "out")

    # Then
    assert "missing-anchor" in str(error.value)
    assert "0 times" in str(error.value)


def test_apply_preserves_crlf_in_modified_fixture_file(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    output = tmp_path / "out"

    # When
    apply(pack, _standard_manifest(), output)

    # Then
    raw = (output / "shaders/world0/composite.fsh").read_bytes()
    assert b"#define OVERWORLD\r\n#define ADASTRA_PRESET 1\r\n" in raw
    assert raw.count(b"\n") == raw.count(b"\r\n")


def test_insert_at_eof_separates_line_and_preserves_missing_final_newline(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    target = pack / "shaders/world0/composite.fsh"
    target.write_bytes(target.read_bytes().rstrip(b"\r\n"))
    manifest = Manifest(
        (
            InsertAfterOp(
                "append-marker",
                "insert_after",
                "shaders/world0/composite.fsh",
                "exercise EOF insertion",
                "n/a",
                '#include "/program/composite.glsl"',
                "#define AFTER_INCLUDE 1",
            ),
        ),
    )

    # When
    apply(pack, manifest, tmp_path / "out")

    # Then
    raw = (tmp_path / "out/shaders/world0/composite.fsh").read_bytes()
    assert raw.endswith(b'composite.glsl"\r\n#define AFTER_INCLUDE 1')


def test_apply_is_byte_deterministic(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    first = tmp_path / "first"
    second = tmp_path / "second"

    # When
    apply(pack, _standard_manifest(), first)
    apply(pack, _standard_manifest(), second)

    # Then
    assert _tree_hashes(first) == _tree_hashes(second)


def test_apply_leaves_untouched_files_byte_identical(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    relative = Path("shaders/world0/gbuffers_block.fsh")
    original = (pack / relative).read_bytes()

    # When
    apply(pack, _standard_manifest(), tmp_path / "out")

    # Then
    assert (tmp_path / "out" / relative).read_bytes() == original


def test_create_file_refuses_to_overwrite_pack_copy(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    manifest = Manifest(
        (
            CreateFileOp(
                "overwrite-existing",
                "create_file",
                "shaders/lib/fixture.glsl",
                "exercise overwrite refusal",
                "n/a",
                "replacement",
            ),
        ),
    )

    # When
    with pytest.raises(OpError) as error:
        apply(pack, manifest, tmp_path / "out")

    # Then
    assert "overwrite-existing" in str(error.value)
    assert "shaders/lib/fixture.glsl" in str(error.value)


def test_apply_reports_invalid_utf8_target_path(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    (pack / "shaders/lib/fixture.glsl").write_bytes(b"\xff")

    # When
    with pytest.raises(OpError) as error:
        apply(pack, _replace_manifest("anchor", "decode-target"), tmp_path / "out")

    # Then
    assert "decode-target" in str(error.value)
    assert "shaders/lib/fixture.glsl" in str(error.value)
    assert "UTF-8" in str(error.value)


def test_check_reports_every_pristine_operation_ok(fixture_pack: FixturePack) -> None:
    # Given
    pack = fixture_pack()

    # When
    report = check(pack, _standard_manifest())

    # Then
    assert report.all_ok
    assert {result.status for result in report.results} == {"ok"}


def test_check_reports_exact_mutated_operation_id(fixture_pack: FixturePack) -> None:
    # Given
    pack = fixture_pack()
    target = pack / "shaders/lib/fixture.glsl"
    target.write_bytes(target.read_bytes().replace(b"fixture_dimension = 0", b"fixture_dimension = 9"))

    # When
    report = check(pack, _standard_manifest())

    # Then
    failures = [(result.op_id, result.status) for result in report.results if result.status != "ok"]
    assert failures == [("replace-fixture-value", "anchor-not-found")]

