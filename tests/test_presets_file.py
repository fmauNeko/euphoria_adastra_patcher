from __future__ import annotations

from pathlib import Path
import re

import pytest

from patcher.engine import apply
from patcher.manifest import load_manifest


PACK = Path("ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3")
PRESET_PATH = Path("shaders/lib/shaderSettings/adAstraPresets.glsl")
MACROS = (
    "ADASTRA_LIGHT_MULT",
    "ADASTRA_LIGHT_COLOR",
    "ADASTRA_AMBIENT_DAY",
    "ADASTRA_AMBIENT_NIGHT",
    "ADASTRA_SKY_UP",
    "ADASTRA_SKY_MID",
    "ADASTRA_SKY_HORIZON",
    "ADASTRA_SUNSET_TINT",
    "ADASTRA_SUN_SIZE_MULT",
    "ADASTRA_SUN_VISIBLE",
    "ADASTRA_SUN_GLARE_MULT",
    "ADASTRA_MOON_VISIBLE",
    "ADASTRA_STARS_DAYLIGHT",
    "ADASTRA_STAR_AMOUNT_OFFSET",
    "ADASTRA_STAR_BRIGHTNESS_MULT",
    "ADASTRA_FOG_COLOR",
    "ADASTRA_FOG_DENSITY_MULT",
    "ADASTRA_CLOUDS_ENABLED",
    "ADASTRA_WEATHER_RAIN_ENABLED",
    "ADASTRA_WEATHER_SNOW_ENABLED",
    "ADASTRA_VL_MULT",
    "ADASTRA_AURORA_ENABLED",
    "ADASTRA_RAINBOW_ENABLED",
    "ADASTRA_NEBULA_ENABLED",
    "ADASTRA_SUN_ANGLE_OVERRIDE",
)
DIMENSIONS = (
    "MOON",
    "MARS",
    "VENUS",
    "MERCURY",
    "GLACIO",
    "ORBIT",
)


@pytest.fixture
def applied_pack(tmp_path: Path) -> Path:
    output = tmp_path / "patched-pack"
    apply(PACK, load_manifest(Path("patches/manifest.toml")), output)
    return output


def _branches(source: str) -> dict[str, str]:
    starts = list(re.finditer(r"^#(?:ifdef|elif defined) DIM_ADASTRA_(\w+)$", source, re.MULTILINE))
    return {
        match.group(1): source[match.start() : (starts[index + 1].start() if index + 1 < len(starts) else source.find("#endif", match.end()))]
        for index, match in enumerate(starts)
    }


def test_apply_creates_guarded_preset_include(applied_pack: Path) -> None:
    # Given: the real pack and the todo-6 manifest operations are applied.
    preset = (applied_pack / PRESET_PATH).read_text(encoding="utf-8")

    # When: the generated include is inspected.
    # Then: it has the prescribed include guard and all six dimensions.
    assert "#ifndef INCLUDE_ADASTRA_PRESETS" in preset
    assert "#define INCLUDE_ADASTRA_PRESETS" in preset
    assert "#endif //INCLUDE_ADASTRA_PRESETS" in preset
    assert all(f"DIM_ADASTRA_{dimension}" in preset for dimension in DIMENSIONS)


def test_each_preset_branch_defines_complete_macro_family(applied_pack: Path) -> None:
    # Given: the generated preset include split into its six conditional branches.
    branches = _branches((applied_pack / PRESET_PATH).read_text(encoding="utf-8"))

    # When: every branch is checked against the consumer macro contract.
    # Then: every dimension resolves every macro exactly once.
    assert set(branches) == set(DIMENSIONS)
    for branch in branches.values():
        assert all(len(re.findall(rf"^#define {macro}\b", branch, re.MULTILINE)) == 1 for macro in MACROS)


def test_common_includes_presets_before_consumers_and_pinned_values(applied_pack: Path) -> None:
    # Given: the patched common include and generated preset branches.
    common = (applied_pack / "shaders/lib/common.glsl").read_text(encoding="utf-8")
    branches = _branches((applied_pack / PRESET_PATH).read_text(encoding="utf-8"))
    include_offset = common.index('#include "/lib/shaderSettings/adAstraPresets.glsl"')

    # When: inclusion order and normative spot checks are evaluated.
    sun_angle_offset = common.index("#define SUN_ANGLE")

    # Then: common exposes the include before either first use and before SUN_ANGLE.
    references = [match.start() for match in re.finditer("ADASTRA_", common)]
    assert include_offset < min(references)
    assert include_offset < sun_angle_offset
    assert "#define ADASTRA_LIGHT_MULT 3.2" in branches["MERCURY"]
    assert "#define ADASTRA_SUN_SIZE_MULT 0.63" in branches["MARS"]
    assert "#define ADASTRA_SUN_ANGLE_OVERRIDE 25" in branches["MARS"]
    assert "#define ADASTRA_SUN_VISIBLE 0" in branches["VENUS"]
    assert "#define ADASTRA_SUN_GLARE_MULT 0.15" in branches["VENUS"]
    assert "#define ADASTRA_LIGHT_COLOR vec3(1.0, 0.62, 0.38)" in branches["GLACIO"]


def test_space_mod_define_precedes_sky_consumers(applied_pack: Path) -> None:
    # Given: the applied preset include and both program paths that reach the three upstream consumers.
    preset = (applied_pack / PRESET_PATH).read_text(encoding="utf-8")
    common = (applied_pack / "shaders/lib/common.glsl").read_text(encoding="utf-8")
    skybasic = (applied_pack / "shaders/program/gbuffers_skybasic.glsl").read_text(encoding="utf-8")
    skytextured = (applied_pack / "shaders/program/gbuffers_skytextured.glsl").read_text(encoding="utf-8")

    # When: the preset macro gate and concrete include order are inspected.
    expected_gate = """#if defined ADASTRA_PRESET
    #ifndef EUPHORIA_PATCHES_IS_SPACE_MOD_INSTALLED
        #define EUPHORIA_PATCHES_IS_SPACE_MOD_INSTALLED
    #endif
#endif"""

    # Then: preset programs safely define the upstream switch before sky.glsl and the textured-sky consumer.
    assert expected_gate in preset
    assert '#include "/lib/shaderSettings/adAstraPresets.glsl"' in common
    assert skybasic.index('#include "/lib/common.glsl"') < skybasic.index(
        '#include "/lib/atmospherics/sky.glsl"',
    )
    assert skytextured.index('#include "/lib/common.glsl"') < skytextured.index(
        "#ifdef EUPHORIA_PATCHES_IS_SPACE_MOD_INSTALLED",
    )
