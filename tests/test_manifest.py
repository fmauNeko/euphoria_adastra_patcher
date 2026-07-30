from __future__ import annotations

from pathlib import Path

import pytest

from patcher.manifest import (
    CreateFileOp,
    GenerateWorldFoldersOp,
    InsertAfterOp,
    Manifest,
    ManifestError,
    RemapDimensionPropertiesOp,
    ReplaceOnceOp,
    load_manifest,
)


def _write_manifest(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "manifest.toml"
    path.write_text(body, encoding="utf-8")
    return path


def _base_op(op_id: str) -> str:
    return f'''[[op]]
id = "{op_id}"
type = "create_file"
target = "shaders/example.glsl"
rationale = "fixture operation"
science_ref = "n/a"
content = "#version 130\\n"
'''


def test_valid_manifest_round_trips_every_operation_type(tmp_path: Path) -> None:
    path = _write_manifest(
        tmp_path,
        '''[[op]]
id = "replace-anchor"
type = "replace_once"
target = "shaders/example.glsl"
rationale = "replace the fixture anchor"
science_ref = "SCIENCE.md#fixture"
anchor = "old\\nline"
replacement = "new\\nline"

[[op]]
id = "insert-anchor"
type = "insert_after"
target = "shaders/example.glsl"
rationale = "insert fixture content"
science_ref = "n/a"
anchor = "#version 130"
insertion = "#define FIXTURE 1"

[[op]]
id = "create-example"
type = "create_file"
target = "shaders/new.glsl"
rationale = "create a fixture include"
science_ref = "n/a"
content = "#version 130\\n"

[[op]]
id = "generate-folders"
type = "generate_world_folders"
target = "shaders/world0"
rationale = "copy the fixture world"
science_ref = "n/a"
source_folder = "shaders/world0"

[op.folders]
world_moon = ["DIM_ADASTRA_MOON"]
world_orbit = ["DIM_ADASTRA_ORBIT", "DIM_ADASTRA_EARTH_ORBIT"]

[[op]]
id = "remap-dimensions"
type = "remap_dimension_properties"
target = "shaders/dimension.properties"
rationale = "route fixture dimensions"
science_ref = "n/a"
remove_ids = ["ad_astra:moon"]
add_lines = ["dimension.world_moon=ad_astra:moon"]
''',
    )

    manifest = load_manifest(path)

    assert isinstance(manifest, Manifest)
    assert [op.id for op in manifest.ops] == [
        "replace-anchor",
        "insert-anchor",
        "create-example",
        "generate-folders",
        "remap-dimensions",
    ]
    replace = manifest["replace-anchor"]
    assert isinstance(replace, ReplaceOnceOp)
    assert replace.type == "replace_once"
    assert replace.target == "shaders/example.glsl"
    assert replace.rationale == "replace the fixture anchor"
    assert replace.science_ref == "SCIENCE.md#fixture"
    assert replace.anchor == "old\nline"
    assert replace.replacement == "new\nline"

    insert = manifest["insert-anchor"]
    assert isinstance(insert, InsertAfterOp)
    assert insert.target == "shaders/example.glsl"
    assert insert.rationale == "insert fixture content"
    assert insert.science_ref == "n/a"
    assert insert.anchor == "#version 130"
    assert insert.insertion == "#define FIXTURE 1"

    create = manifest["create-example"]
    assert isinstance(create, CreateFileOp)
    assert create.target == "shaders/new.glsl"
    assert create.rationale == "create a fixture include"
    assert create.science_ref == "n/a"
    assert create.content == "#version 130\n"

    generate = manifest["generate-folders"]
    assert isinstance(generate, GenerateWorldFoldersOp)
    assert generate.target == "shaders/world0"
    assert generate.rationale == "copy the fixture world"
    assert generate.science_ref == "n/a"
    assert generate.folders == {
        "world_moon": ["DIM_ADASTRA_MOON"],
        "world_orbit": ["DIM_ADASTRA_ORBIT", "DIM_ADASTRA_EARTH_ORBIT"],
    }
    assert generate.source_folder == "shaders/world0"

    remap = manifest["remap-dimensions"]
    assert isinstance(remap, RemapDimensionPropertiesOp)
    assert remap.target == "shaders/dimension.properties"
    assert remap.rationale == "route fixture dimensions"
    assert remap.science_ref == "n/a"
    assert remap.remove_ids == ["ad_astra:moon"]
    assert remap.add_lines == ["dimension.world_moon=ad_astra:moon"]


def test_real_manifest_operations_are_valid() -> None:
    manifest_path = Path("patches/manifest.toml")

    manifest = load_manifest(manifest_path)

    assert {op.id for op in manifest.ops} >= {
        "create-adastra-presets",
        "include-adastra-presets-in-common",
    }


def test_duplicate_id_is_rejected_with_id(tmp_path: Path) -> None:
    body = _base_op("duplicate-op") + _base_op("duplicate-op")

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "duplicate-op" in str(error.value)
    assert "duplicated" in str(error.value)


def test_missing_rationale_is_rejected_with_id(tmp_path: Path) -> None:
    body = _base_op("missing-rationale").replace(
        'rationale = "fixture operation"\n',
        "",
    )

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "missing-rationale" in str(error.value)


def test_bad_type_is_rejected_with_id(tmp_path: Path) -> None:
    body = _base_op("bad-type").replace('type = "create_file"', 'type = "unknown"')

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "bad-type" in str(error.value)


def test_path_traversal_is_rejected_with_id(tmp_path: Path) -> None:
    body = _base_op("path-traversal").replace(
        'target = "shaders/example.glsl"',
        'target = "shaders/../secret.glsl"',
    )

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "path-traversal" in str(error.value)


def test_empty_anchor_is_rejected_with_id(tmp_path: Path) -> None:
    body = '''[[op]]
id = "empty-anchor"
type = "replace_once"
target = "shaders/example.glsl"
rationale = "fixture operation"
science_ref = "n/a"
anchor = "  \\n  "
replacement = "new"
'''

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "empty-anchor" in str(error.value)


def test_unknown_field_is_rejected_with_id(tmp_path: Path) -> None:
    body = _base_op("unknown-field") + "unexpected = true\n"

    with pytest.raises(ManifestError) as error:
        load_manifest(_write_manifest(tmp_path, body))

    assert "unknown-field" in str(error.value)
    assert "unexpected" in str(error.value)


@pytest.mark.parametrize(
    ("body", "expected_message"),
    [
        ("unexpected = true\n", "unknown top-level field(s)"),
        ('op = "not-an-array"\n', "'op' must be an array of tables"),
        ('op = ["not-a-table"]\n', "op <op-1>: each operation must be a TOML table"),
    ],
)
def test_manifest_structure_errors_name_source_file(
    tmp_path: Path,
    body: str,
    expected_message: str,
) -> None:
    # Given
    path = _write_manifest(tmp_path, body)

    # When
    with pytest.raises(ManifestError) as error:
        load_manifest(path)

    # Then
    assert str(path) in str(error.value)
    assert expected_message in str(error.value)
