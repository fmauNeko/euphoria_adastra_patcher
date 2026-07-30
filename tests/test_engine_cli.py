from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import subprocess
import sys


FixturePack = Callable[[], Path]
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _cli_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "cli-workspace"
    patches = workspace / "patches"
    patches.mkdir(parents=True)
    (patches / "manifest.toml").write_text(
        '''[[op]]
id = "cli-anchor"
type = "replace_once"
target = "shaders/lib/fixture.glsl"
rationale = "exercise CLI check"
science_ref = "n/a"
anchor = "#ifdef OVERWORLD"
replacement = "#if defined OVERWORLD"
''',
        encoding="utf-8",
    )
    return workspace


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


def test_cli_apply_uses_pack_and_out_paths_with_spaces(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _cli_workspace(tmp_path)
    output = tmp_path / "CLI Output + AdAstra"

    # When
    result = _run_cli(workspace, ["apply", "--pack", str(pack), "--out", str(output)])

    # Then
    assert result.returncode == 0, result.stderr
    assert b"#if defined OVERWORLD" in (output / "shaders/lib/fixture.glsl").read_bytes()


def test_cli_check_exits_zero_for_pristine_fixture(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _cli_workspace(tmp_path)

    # When
    result = _run_cli(workspace, ["check", "--pack", str(pack)])

    # Then
    assert result.returncode == 0, result.stderr
    assert "cli-anchor" in result.stdout
    assert "ok" in result.stdout


def test_cli_check_exits_one_and_names_mutated_op(
    fixture_pack: FixturePack,
    tmp_path: Path,
) -> None:
    # Given
    pack = fixture_pack()
    workspace = _cli_workspace(tmp_path)
    target = pack / "shaders/lib/fixture.glsl"
    target.write_bytes(target.read_bytes().replace(b"#ifdef OVERWORLD", b"#ifdef OTHERWORLD"))

    # When
    result = _run_cli(workspace, ["check", "--pack", str(pack)])

    # Then
    assert result.returncode == 1
    assert "cli-anchor" in result.stdout
    assert "anchor-not-found" in result.stdout
