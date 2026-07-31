from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from patcher.archive import default_archive_path, write_archive
from patcher.engine import PackError


FixturePack = Callable[[], Path]
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _run_cli(cwd: Path, command: list[str]) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "patcher", *command],
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def _entry_names(archive: Path) -> list[str]:
    with zipfile.ZipFile(archive) as bundle:
        return bundle.namelist()


def test_archive_places_shaders_at_zip_root(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    archive = tmp_path / "packed.zip"

    # When
    write_archive(pack, archive)

    # Then
    names = _entry_names(archive)
    assert "shaders/" in names
    assert "shaders/dimension.properties" in names
    assert not [name for name in names if name.startswith(f"{pack.name}/")]


def test_archive_entry_names_use_forward_slashes(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    archive = tmp_path / "packed.zip"

    # When
    write_archive(pack, archive)

    # Then
    assert not [name for name in _entry_names(archive) if "\\" in name]


def test_archive_is_byte_reproducible_across_mtime_changes(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"

    # When
    write_archive(pack, first)
    os.utime(pack / "shaders" / "dimension.properties", (86400, 86400))
    write_archive(pack, second)

    # Then
    assert first.read_bytes() == second.read_bytes()


def test_archive_reports_counts_matching_the_tree(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    archive = tmp_path / "packed.zip"

    # When
    report = write_archive(pack, archive)

    # Then
    assert report.file_count == len([path for path in pack.rglob("*") if path.is_file()])
    assert report.directory_count == len([path for path in pack.rglob("*") if path.is_dir()])


def test_archive_replaces_an_existing_archive(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    archive = tmp_path / "packed.zip"
    archive.write_bytes(b"stale")

    # When
    write_archive(pack, archive)

    # Then
    assert "shaders/dimension.properties" in _entry_names(archive)


def test_archive_rejects_a_tree_without_a_shaders_directory(tmp_path: Path) -> None:
    # Given
    dist = tmp_path / "no-shaders"
    dist.mkdir()
    (dist / "readme.txt").write_text("nothing here", encoding="utf-8")

    # When / Then
    with pytest.raises(PackError, match="no shaders/ directory"):
        write_archive(dist, tmp_path / "packed.zip")


def test_archive_refuses_to_write_inside_the_dist_tree(
    fixture_pack: FixturePack,
) -> None:
    # Given
    pack = fixture_pack()

    # When / Then
    with pytest.raises(PackError, match="outside the dist directory"):
        write_archive(pack, pack / "packed.zip")


def test_archive_leaves_no_staging_file_behind(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    archive = tmp_path / "packed.zip"

    # When
    write_archive(pack, archive)

    # Then
    assert archive.is_file()
    assert not [path.name for path in tmp_path.iterdir() if path.name.endswith(".tmp")]


def test_default_archive_path_preserves_dotted_pack_names() -> None:
    # Given
    dist = Path("dist/ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3 + AdAstra")

    # When
    archive = default_archive_path(dist)

    # Then
    assert archive.name == (
        "ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3 + AdAstra.zip"
    )


def test_cli_package_writes_a_sibling_zip_by_default(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()

    # When
    result = _run_cli(tmp_path, ["package", "--dist", str(pack)])

    # Then
    assert result.returncode == 0, result.stderr
    archive = pack.parent / f"{pack.name}.zip"
    assert archive.is_file()
    assert "shaders/dimension.properties" in _entry_names(archive)


def test_cli_package_reports_failure_for_a_missing_tree(tmp_path: Path) -> None:
    # When
    result = _run_cli(tmp_path, ["package", "--dist", str(tmp_path / "absent")])

    # Then
    assert result.returncode == 1
    assert "does not exist" in result.stderr
