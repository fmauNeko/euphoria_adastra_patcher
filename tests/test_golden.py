from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Final, assert_never

import pytest

from patcher.engine import apply
from patcher.manifest import (
    CreateFileOp,
    GenerateWorldFoldersOp,
    InsertAfterOp,
    Manifest,
    RemapDimensionPropertiesOp,
    ReplaceOnceOp,
    load_manifest,
)


ROOT: Final = Path(__file__).resolve().parents[1]
REAL_PACK: Final = ROOT / "ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3"
MANIFEST_PATH: Final = ROOT / "patches" / "manifest.toml"
GOLDEN_PATH: Final = ROOT / "patches" / "golden_files.txt"


def _pack_files(root: Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
    }


def _expected_golden_files(pack: Path, manifest: Manifest) -> set[str]:
    expected: set[str] = set()
    for op in manifest.ops:
        match op:
            case GenerateWorldFoldersOp():
                source_root = pack / op.source_folder
                source_files = tuple(
                    path for path in source_root.iterdir() if path.is_file()
                )
                for folder in op.folders:
                    expected.update(
                        (source_root.parent / folder / source.name)
                        .relative_to(pack)
                        .as_posix()
                        for source in source_files
                    )
            case (
                ReplaceOnceOp()
                | InsertAfterOp()
                | CreateFileOp()
                | RemapDimensionPropertiesOp()
            ):
                expected.add(op.target)
            case unreachable:
                assert_never(unreachable)
    return expected


def _changed_files(pristine: Path, applied: Path) -> set[str]:
    changed: set[str] = set()
    for relative_path in _pack_files(pristine) | _pack_files(applied):
        pristine_file = pristine / relative_path
        applied_file = applied / relative_path
        if (
            not pristine_file.is_file()
            or not applied_file.is_file()
            or pristine_file.read_bytes() != applied_file.read_bytes()
        ):
            changed.add(relative_path)
    return changed


def _tree_hashes(root: Path) -> dict[str, str]:
    return {
        relative_path: sha256((root / relative_path).read_bytes()).hexdigest()
        for relative_path in _pack_files(root)
    }


def _stored_golden_files() -> list[str]:
    raw = GOLDEN_PATH.read_bytes()
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    lines = raw.decode("utf-8").splitlines()
    assert all(lines)
    return lines


@pytest.fixture
def real_manifest() -> Manifest:
    return load_manifest(MANIFEST_PATH)


def test_real_apply_changes_exactly_manifest_and_generated_files(
    tmp_path: Path,
    real_manifest: Manifest,
) -> None:
    # Given: the pristine real pack and its complete manifest
    applied = tmp_path / "applied + AdAstra"

    # When: the full patch is applied to an isolated output directory
    apply(REAL_PACK, real_manifest, applied)

    # Then: only manifest targets and generated world-folder files differ
    expected = _expected_golden_files(REAL_PACK, real_manifest)
    assert _stored_golden_files() == sorted(expected)
    actual = _changed_files(REAL_PACK, applied)
    assert actual == expected, (
        f"missing={sorted(expected - actual)!r}; "
        f"unexpected={sorted(actual - expected)!r}"
    )


def test_real_apply_is_byte_deterministic(
    tmp_path: Path,
    real_manifest: Manifest,
) -> None:
    # Given: the same pristine pack and manifest
    first = tmp_path / "first output + AdAstra"
    second = tmp_path / "second output + AdAstra"

    # When: the complete patch is applied twice to separate directories
    apply(REAL_PACK, real_manifest, first)
    apply(REAL_PACK, real_manifest, second)

    # Then: every relative file has the same SHA-256 in both trees
    assert _tree_hashes(first) == _tree_hashes(second)
