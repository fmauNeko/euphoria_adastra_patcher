from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Final

import pytest

from patcher.engine import OpError, apply, check
from patcher.manifest import GenerateWorldFoldersOp, Manifest, load_manifest


PROJECT_ROOT: Final = Path(__file__).resolve().parents[1]
REAL_PACK: Final = PROJECT_ROOT / "ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3"
MANIFEST_PATH: Final = PROJECT_ROOT / "patches/manifest.toml"
WORLD_FOLDERS: Final = {
    "world_moon": "DIM_ADASTRA_MOON",
    "world_mars": "DIM_ADASTRA_MARS",
    "world_venus": "DIM_ADASTRA_VENUS",
    "world_mercury": "DIM_ADASTRA_MERCURY",
    "world_glacio": "DIM_ADASTRA_GLACIO",
    "world_orbit": "DIM_ADASTRA_ORBIT",
}
DIMENSION_IDS: Final = {
    "world_moon": ("ad_astra:moon",),
    "world_mars": ("ad_astra:mars",),
    "world_venus": ("ad_astra:venus",),
    "world_mercury": ("ad_astra:mercury",),
    "world_glacio": ("ad_astra:glacio",),
    "world_orbit": (
        "ad_astra:earth_orbit",
        "ad_astra:moon_orbit",
        "ad_astra:mars_orbit",
        "ad_astra:venus_orbit",
        "ad_astra:mercury_orbit",
        "ad_astra:glacio_orbit",
    ),
}
FixturePack = Callable[[], Path]


def _generate_world_folders_manifest() -> Manifest:
    return Manifest(
        (
            GenerateWorldFoldersOp(
                "generate-test-world",
                "generate_world_folders",
                "shaders/world0",
                "exercise missing wrapper marker",
                "n/a",
                {"world_moon": ["DIM_ADASTRA_MOON"]},
                "shaders/world0",
            ),
        ),
    )


@pytest.fixture(scope="module")
def real_output(tmp_path_factory: pytest.TempPathFactory) -> Path:
    output = tmp_path_factory.mktemp("worldgen") / "Patched Pack + AdAstra"
    apply(REAL_PACK, load_manifest(MANIFEST_PATH), output)
    return output


def test_generate_world_folders_replicates_the_complete_world0_set(real_output: Path) -> None:
    # Given
    source_names = {path.name for path in (REAL_PACK / "shaders/world0").iterdir() if path.is_file()}

    # When
    generated_names = {
        folder: {path.name for path in (real_output / "shaders" / folder).iterdir() if path.is_file()}
        for folder in WORLD_FOLDERS
    }

    # Then
    assert len(source_names) == 88
    assert all(names == source_names for names in generated_names.values())


def test_generated_files_add_only_value_form_markers_and_preserve_bytes(real_output: Path) -> None:
    # Given
    source_root = REAL_PACK / "shaders/world0"

    # When
    for folder, dimension_define in WORLD_FOLDERS.items():
        marker = f"#define ADASTRA_PRESET 1\r\n#define {dimension_define} 1\r\n".encode()
        for source in source_root.iterdir():
            original = source.read_bytes()
            anchor = b"#define OVERWORLD\r\n"
            expected = original.replace(anchor, anchor + marker, 1) if anchor in original else original

            # Then
            generated = (real_output / "shaders" / folder / source.name).read_bytes()
            assert generated == expected, f"unexpected generated content: {folder}/{source.name}"
            assert generated.count(b"#define ADASTRA_PRESET 1") == (1 if anchor in original else 0)
            assert generated.count(f"#define {dimension_define} 1".encode()) == (
                1 if anchor in original else 0
            )


def test_world0_a123_anomaly_is_preserved_in_exactly_seven_dist_files(real_output: Path) -> None:
    # Given
    all_files = (path for path in real_output.rglob("*") if path.is_file())

    # When
    matches = [path for path in all_files if b"a123" in path.read_bytes()]

    # Then
    assert len(matches) == 7
    assert {path.parent.name for path in matches} == {"world0", *WORLD_FOLDERS}
    assert {path.name for path in matches} == {"gbuffers_block_translucent.fsh"}


def test_dimension_properties_maps_all_ad_astra_ids_once_in_modern_branch(real_output: Path) -> None:
    # Given
    text = (real_output / "shaders/dimension.properties").read_text(encoding="utf-8")

    # When
    modern, separator, legacy = text.partition("#else")
    mappings: dict[str, tuple[str, ...]] = {}
    for line in modern.splitlines():
        if line.startswith("dimension.world_"):
            key, value = line.split("=", 1)
            mappings[key.removeprefix("dimension.")] = tuple(value.split())

    # Then
    assert separator == "#else"
    assert mappings == DIMENSION_IDS
    assigned_ids = [dimension_id for ids in mappings.values() for dimension_id in ids]
    assert len(assigned_ids) == 11
    assert len(set(assigned_ids)) == 11
    assert "ad_astra:" not in modern.partition("# End")[0]
    assert "ad_astra:" not in modern.partition("# End")[2].partition("dimension.world_moon=")[0]
    assert "ad_astra:" not in legacy
    assert "dimension.world_" not in legacy
    assert "dimension.world0=*" in modern
    assert "the_bumblezone:the_bumblezone" in modern
    assert "prominent:unholy_prison prominent:end_of_time" in modern


def test_generate_world_folders_names_wrapper_missing_overworld(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    wrapper = pack / "shaders/world0/composite.fsh"
    wrapper.write_bytes(wrapper.read_bytes().replace(b"#define OVERWORLD\r\n", b""))
    manifest = _generate_world_folders_manifest()

    # When
    with pytest.raises(OpError) as error:
        apply(pack, manifest, tmp_path / "output")

    # Then
    assert "generate-test-world" in str(error.value)
    assert "composite.fsh" in str(error.value)
    assert "#define OVERWORLD" in str(error.value)


def test_check_rejects_wrapper_missing_overworld(
    fixture_pack: FixturePack,
) -> None:
    # Given
    pack = fixture_pack()
    wrapper = pack / "shaders/world0/composite.fsh"
    wrapper.write_bytes(wrapper.read_bytes().replace(b"#define OVERWORLD\r\n", b""))

    # When
    report = check(pack, _generate_world_folders_manifest())

    # Then
    result = report.results[0]
    assert result.status == "content-mismatch"
    assert result.detail is not None
    assert "composite.fsh" in result.detail
    assert not report.all_ok


def test_check_rejects_mutated_real_remap_anchor(tmp_path: Path) -> None:
    # Given
    pack = tmp_path / "mutated-real-pack"
    shutil.copytree(REAL_PACK, pack)
    target = pack / "shaders/dimension.properties"
    pristine = target.read_bytes()
    anchor = b"ad_astra:venus ad_astra:mercury \\\r\n"
    mutation = b"ad_astra:venus ad_astra:mercuryX \\\r\n"
    assert pristine.count(anchor) == 1
    target.write_bytes(pristine.replace(anchor, mutation, 1))

    # When
    report = check(pack, load_manifest(MANIFEST_PATH))

    # Then
    result = next(item for item in report.results if item.op_id == "remap-adastra-dimensions")
    assert result.status == "content-mismatch"
    assert result.detail is not None
    assert "ad_astra:mercury=0" in result.detail
    assert not report.all_ok
