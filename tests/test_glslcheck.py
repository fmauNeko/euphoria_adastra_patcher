from __future__ import annotations

from pathlib import Path

import pytest

from patcher.__main__ import main
from patcher.engine import apply
from patcher.manifest import load_manifest


PACK = Path("ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3")
MANIFEST = Path("patches/manifest.toml")
DIMENSIONS = (
    ("world_moon", "DIM_ADASTRA_MOON"),
    ("world_mars", "DIM_ADASTRA_MARS"),
    ("world_venus", "DIM_ADASTRA_VENUS"),
    ("world_mercury", "DIM_ADASTRA_MERCURY"),
    ("world_glacio", "DIM_ADASTRA_GLACIO"),
    ("world_orbit", "DIM_ADASTRA_ORBIT"),
)


def _write_shader(shaders: Path, relative: str, source: str) -> None:
    target = shaders / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")


def _valid_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "applied"
    shaders = dist / "shaders"
    branches = []
    for index, (_, dimension) in enumerate(DIMENSIONS):
        directive = f"#ifdef {dimension}" if index == 0 else f"#elif defined {dimension}"
        branches.extend((directive, "#define ADASTRA_VALUE 1.0"))
    _write_shader(
        shaders,
        "lib/shaderSettings/adAstraPresets.glsl",
        "\n".join((*branches, "#endif", "")),
    )
    _write_shader(
        shaders,
        "lib/common.glsl",
        """#ifndef COMMON_FILE_INCLUDED
#define COMMON_FILE_INCLUDED
#include "/lib/shaderSettings/adAstraPresets.glsl"
#endif
""",
    )
    _write_shader(
        shaders,
        "program/main.glsl",
        """#if defined ADASTRA_PRESET
float presetValue = ADASTRA_VALUE;
#endif
""",
    )
    for folder, dimension in DIMENSIONS:
        _write_shader(
            shaders,
            f"{folder}/composite.fsh",
            f"""#version 430 compatibility
#define OVERWORLD
#define ADASTRA_PRESET 1
#define {dimension} 1
#include "/lib/common.glsl"
#include "/program/main.glsl"
""",
        )
    return dist


def test_validate_accepts_real_applied_output(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: the real pristine pack has been fully applied into an isolated directory.
    output = tmp_path / "real-applied"
    apply(PACK, load_manifest(MANIFEST), output)

    # When: standalone validation inspects the complete applied shader tree.
    exit_code = main(["validate", "--dist", str(output)])

    # Then: every structural check passes.
    assert exit_code == 0, capsys.readouterr().err


def test_validate_names_unbalanced_preprocessor_directive(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: an otherwise valid applied tree has an unmatched #endif.
    dist = _valid_dist(tmp_path)
    target = dist / "shaders/program/main.glsl"
    target.write_text(f"{target.read_text(encoding='utf-8')}#endif\n", encoding="utf-8")

    # When: standalone validation inspects the broken tree.
    exit_code = main(["validate", "--dist", str(dist)])

    # Then: the balance diagnostic names the source file and line.
    error = capsys.readouterr().err
    assert exit_code == 1
    assert "[preprocessor-balance]" in error
    assert "program/main.glsl:4" in error


def test_validate_names_undefined_dimension_marker(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: patched program code references a marker no generated wrapper defines.
    dist = _valid_dist(tmp_path)
    target = dist / "shaders/program/main.glsl"
    target.write_text(
        f"{target.read_text(encoding='utf-8')}#ifdef DIM_ADASTRA_TYPO\n#endif\n",
        encoding="utf-8",
    )

    # When: standalone validation inspects the broken tree.
    exit_code = main(["validate", "--dist", str(dist)])

    # Then: definition coverage names the typo and its source location.
    error = capsys.readouterr().err
    assert exit_code == 1
    assert "[macro-definition-coverage]" in error
    assert "DIM_ADASTRA_TYPO" in error
    assert "program/main.glsl:4" in error


def test_validate_names_dangling_generated_wrapper_include(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: one generated wrapper includes a root-relative file that does not exist.
    dist = _valid_dist(tmp_path)
    target = dist / "shaders/world_moon/composite.fsh"
    target.write_text(
        f'{target.read_text(encoding="utf-8")}#include "/lib/missing.glsl"\n',
        encoding="utf-8",
    )

    # When: standalone validation inspects the broken tree.
    exit_code = main(["validate", "--dist", str(dist)])

    # Then: include resolution names the wrapper, line, and dead target.
    error = capsys.readouterr().err
    assert exit_code == 1
    assert "[include-resolution]" in error
    assert "world_moon/composite.fsh:7" in error
    assert "/lib/missing.glsl" in error


def test_validate_names_macro_missing_from_one_dimension_branch(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: a consumed preset macro is absent from the Moon branch only.
    dist = _valid_dist(tmp_path)
    target = dist / "shaders/lib/shaderSettings/adAstraPresets.glsl"
    source = target.read_text(encoding="utf-8")
    target.write_text(source.replace("#define ADASTRA_VALUE 1.0\n", "", 1), encoding="utf-8")

    # When: standalone validation inspects the broken tree.
    exit_code = main(["validate", "--dist", str(dist)])

    # Then: completeness names the missing macro and dimension branch.
    error = capsys.readouterr().err
    assert exit_code == 1
    assert "[macro-completeness]" in error
    assert "ADASTRA_VALUE" in error
    assert "DIM_ADASTRA_MOON" in error


def test_validate_names_wrong_program_include_order(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: one program wrapper includes its implementation before common.glsl.
    dist = _valid_dist(tmp_path)
    target = dist / "shaders/world_moon/composite.fsh"
    source = target.read_text(encoding="utf-8")
    target.write_text(
        source.replace(
            '#include "/lib/common.glsl"\n#include "/program/main.glsl"',
            '#include "/program/main.glsl"\n#include "/lib/common.glsl"',
        ),
        encoding="utf-8",
    )

    # When: standalone validation inspects the broken tree.
    exit_code = main(["validate", "--dist", str(dist)])

    # Then: include order names the wrapper and required first include.
    error = capsys.readouterr().err
    assert exit_code == 1
    assert "[include-order]" in error
    assert "world_moon/composite.fsh:5" in error
    assert "/lib/common.glsl" in error
