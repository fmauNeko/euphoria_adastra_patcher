from __future__ import annotations

from collections.abc import Callable
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import TypeAlias

import pytest

from patcher.baseline import generate, verify
from patcher.engine import PackError
from patcher.manifest import Manifest, ReplaceOnceOp


FixturePack = Callable[[], Path]
JsonValue: TypeAlias = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _manifest() -> Manifest:
    return Manifest(
        (
            ReplaceOnceOp(
                "replace-fixture-value",
                "replace_once",
                "shaders/lib/fixture.glsl",
                "exercise baseline target collection",
                "n/a",
                "const int fixture_dimension = 0;",
                "const int fixture_dimension = 7;",
            ),
        ),
    )


def _run_cli(workspace: Path, command: list[str]) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "patcher", *command],
        cwd=workspace,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def _workspace_with_manifest(tmp_path: Path) -> Path:
    workspace = tmp_path / "baseline-workspace"
    patches = workspace / "patches"
    patches.mkdir(parents=True)
    (patches / "manifest.toml").write_text(
        '''[[op]]
id = "replace-fixture-value"
type = "replace_once"
target = "shaders/lib/fixture.glsl"
rationale = "exercise baseline target collection"
science_ref = "n/a"
anchor = "const int fixture_dimension = 0;"
replacement = "const int fixture_dimension = 7;"
''',
        encoding="utf-8",
    )
    return workspace


def test_generate_then_verify_round_trip_is_clean(fixture_pack: FixturePack) -> None:
    # Given
    pack = fixture_pack()

    # When
    baseline = generate(pack, _manifest())
    report = verify(pack, baseline, Path("patches/baseline.json"))

    # Then
    assert baseline["pack_name"] == pack.name
    assert [entry["path"] for entry in baseline["files"]] == sorted(
        entry["path"] for entry in baseline["files"]
    )
    assert report.all_ok
    assert {result.status for result in report.results} == {"ok"}


@pytest.mark.parametrize(
    ("baseline", "expected_message"),
    [
        ({"pack_name": "fixture", "files": {}}, "'files' must be an array"),
        ({"pack_name": "fixture", "files": [None]}, "file entry 1 must be a table"),
        (
            {"pack_name": "fixture", "files": [{"path": "x", "sha256": "y", "size": "1"}]},
            "file entry 1 must contain string path, string sha256, and integer size",
        ),
        ({"pack_name": 1, "files": []}, "'pack_name' must be a string"),
    ],
)
def test_verify_schema_errors_name_baseline_path(
    fixture_pack: FixturePack,
    tmp_path: Path,
    baseline: dict[str, JsonValue],
    expected_message: str,
) -> None:
    # Given
    pack = fixture_pack()
    baseline_path = tmp_path / "patches" / "baseline.json"

    # When
    with pytest.raises(PackError) as error:
        verify(pack, baseline, baseline_path)

    # Then
    assert str(baseline_path) in str(error.value)
    assert expected_message in str(error.value)


def test_generate_is_byte_deterministic(fixture_pack: FixturePack) -> None:
    # Given
    pack = fixture_pack()

    # When
    first = generate(pack, _manifest())
    second = generate(pack, _manifest())

    # Then
    assert json.dumps(first, sort_keys=True, indent=2) == json.dumps(second, sort_keys=True, indent=2)


def test_cli_baseline_write_regenerates_file(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    workspace = _workspace_with_manifest(tmp_path)

    # When
    result = _run_cli(workspace, ["baseline", "--write", "--pack", str(pack)])

    # Then
    assert result.returncode == 0, result.stderr
    written = json.loads((workspace / "patches" / "baseline.json").read_text(encoding="utf-8"))
    assert written == generate(pack, _manifest())


def test_verify_base_names_baseline_file_for_non_object(fixture_pack: FixturePack, tmp_path: Path) -> None:
    # Given
    pack = fixture_pack()
    workspace = _workspace_with_manifest(tmp_path)
    baseline_path = workspace / "patches" / "baseline.json"
    baseline_path.write_text("[]", encoding="utf-8")

    # When
    result = _run_cli(workspace, ["verify-base", "--pack", str(pack)])

    # Then
    assert result.returncode == 1
    assert str(Path("patches/baseline.json")) in result.stderr
    assert "must be a JSON object" in result.stderr


def test_verify_base_names_baseline_file_for_invalid_json(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _workspace_with_manifest(tmp_path)
    baseline_path = workspace / "patches" / "baseline.json"
    baseline_path.write_text("not json", encoding="utf-8")

    # When
    result = _run_cli(workspace, ["verify-base", "--pack", str(pack)])

    # Then
    assert result.returncode == 1
    assert str(Path("patches/baseline.json")) in result.stderr
    assert "invalid JSON" in result.stderr
    assert "Traceback" not in result.stderr


def test_verify_base_names_baseline_file_for_pack_name_mismatch(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _workspace_with_manifest(tmp_path)
    baseline = generate(pack, _manifest())
    baseline["pack_name"] = "different-pack"
    baseline_path = workspace / "patches" / "baseline.json"
    baseline_path.write_text(json.dumps(baseline, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    # When
    result = _run_cli(workspace, ["verify-base", "--pack", str(pack)])

    # Then
    assert result.returncode == 1
    assert str(Path("patches/baseline.json")) in result.stderr
    assert "pack name does not match pack folder name" in result.stderr


def test_verify_base_reports_changed_file_and_exits_one(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _workspace_with_manifest(tmp_path)
    baseline = generate(pack, _manifest())
    baseline_path = workspace / "patches" / "baseline.json"
    baseline_path.write_text(json.dumps(baseline, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    target = pack / "shaders/lib/fixture.glsl"
    raw = bytearray(target.read_bytes())
    raw[0] ^= 0x01
    target.write_bytes(raw)

    # When
    result = _run_cli(workspace, ["verify-base", "--pack", str(pack)])

    # Then
    assert result.returncode == 1
    assert "shaders/lib/fixture.glsl" in result.stdout
    assert "changed" in result.stdout
