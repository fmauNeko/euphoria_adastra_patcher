from __future__ import annotations

import re
import tomllib
from pathlib import Path

from patcher.engine import apply
from patcher.manifest import InsertAfterOp, load_manifest


PACK = Path("ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3")
MANIFEST = Path("patches/manifest.toml")


def _assert_preprocessor_balanced(source: str) -> None:
    stack: list[str] = []
    opening = {"#if", "#ifdef", "#ifndef"}
    alternatives = {"#elif", "#else"}
    for line_number, line in enumerate(source.splitlines(), start=1):
        fields = line.strip().split(maxsplit=1)
        directive = fields[0] if fields and fields[0].startswith("#") else ""
        if directive in opening:
            stack.append(f"{directive} at line {line_number}")
        elif directive in alternatives:
            assert stack, f"{directive} at line {line_number} has no open conditional"
        elif directive == "#endif":
            assert stack, f"#endif at line {line_number} has no open conditional"
            stack.pop()
    assert not stack, f"unclosed preprocessor conditionals: {stack}"


def _manifest_define_names(op_id: str) -> tuple[str, ...]:
    manifest_data = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    insertion = next(op["insertion"] for op in manifest_data["op"] if op["id"] == op_id)
    return tuple(
        dict.fromkeys(
            match.group(1)
            for match in re.finditer(r"^\s*#define\s+([A-Za-z_]\w*)\b", insertion, re.MULTILINE)
        )
    )


def _matching_line_numbers(source: str, pattern: re.Pattern[str]) -> list[int]:
    return [
        line_number
        for line_number, line in enumerate(source.splitlines(), start=1)
        if pattern.match(line) is not None
    ]


def _declaration_line_numbers(source: str, name: str, *, uniforms: bool) -> list[int]:
    escaped = re.escape(name)
    if uniforms:
        pattern = re.compile(rf"^\s*uniform\b[^;]*\b{escaped}\b")
    else:
        pattern = re.compile(rf"^\s*(?:const\s+)?float\s+{escaped}\b")
    return _matching_line_numbers(source, pattern)


def test_weather_macro_override_ordering(tmp_path: Path) -> None:
    # Given: the real pack, the manifest op, and the macro names parsed from its insertion block.
    manifest = load_manifest(MANIFEST)
    output = tmp_path / "patched-pack"
    apply(PACK, manifest, output)
    op = manifest["gate-adastra-dry-weather-side-channels"]
    assert isinstance(op, InsertAfterOp)
    overridden_names = _manifest_define_names(op.id)
    common = (output / "shaders/lib/common.glsl").read_text(encoding="utf-8")
    uniforms = (output / "shaders/lib/uniforms.glsl").read_text(encoding="utf-8")

    # When: the applied shader tree is checked for declaration-before-define ordering.
    common_define_lines = _matching_line_numbers(
        common,
        re.compile(rf"^\s*#define\s+({'|'.join(map(re.escape, overridden_names))})\b"),
    )
    assert len(common_define_lines) == len(overridden_names)

    # Then: every overridden identifier's define lands after every declaration of that identifier in common.glsl and uniforms.glsl.
    for name in overridden_names:
        define_line = _matching_line_numbers(
            common,
            re.compile(rf"^\s*#define\s+{re.escape(name)}\b"),
        )
        assert len(define_line) == 1
        declaration_lines = _declaration_line_numbers(common, name, uniforms=False)
        declaration_lines.extend(_declaration_line_numbers(uniforms, name, uniforms=True))
        assert declaration_lines, f"{name} has no declaration in shaders/lib/common.glsl or shaders/lib/uniforms.glsl"
        assert define_line[0] > max(declaration_lines), (
            f"{name} define must follow all declarations; define at line {define_line[0]} "
            f"but declarations end at line {max(declaration_lines)}"
        )


def test_celestial(tmp_path: Path) -> None:
    # Given: the pristine celestial shaders and the shared manifest.
    manifest = load_manifest(MANIFEST)
    skytextured_path = Path("shaders/program/gbuffers_skytextured.glsl")
    pristine_skytextured = (PACK / skytextured_path).read_bytes()
    pristine_common = (PACK / "shaders/lib/common.glsl").read_text(encoding="utf-8")

    # When: all manifest operations are applied to an isolated pack copy.
    output = tmp_path / "patched-pack"
    apply(PACK, manifest, output)
    stars = (output / "shaders/lib/atmospherics/stars.glsl").read_text(encoding="utf-8")
    skybasic = (output / "shaders/program/gbuffers_skybasic.glsl").read_text(encoding="utf-8")
    common = (output / "shaders/lib/common.glsl").read_text(encoding="utf-8")

    # Then: stars consume preset amount, daylight, and brightness controls.
    assert "starAmount -= float(ADASTRA_STAR_AMOUNT_OFFSET);" in stars
    assert "#if !defined DAYLIGHT_STARS && (!defined ADASTRA_PRESET || ADASTRA_STARS_DAYLIGHT == 0)" in stars
    assert "stars *= ADASTRA_STAR_BRIGHTNESS_MULT;" in stars
    assert "star *= pow2(pow2(invNoonFactor2)) * (1.0 - 0.5 * sunVisibility);" in stars
    _assert_preprocessor_balanced(stars)

    # Then: the procedural sun is resized, visibility-selects a faint glare, and the original moon path is gated.
    assert "ADASTRA_SUN_SIZE_MULT * ADASTRA_SUN_SIZE_MULT" in skybasic
    assert "float sunGlareMixer = sqrt1(sunMoonMixer) * ADASTRA_SUN_GLARE_MULT;" in skybasic
    assert "float(ADASTRA_SUN_VISIBLE)" in skybasic
    assert "#if defined ADASTRA_PRESET && ADASTRA_MOON_VISIBLE == 0" in skybasic
    assert "if (moonPhase >= 1)" in skybasic
    assert "float moonPhaseVdosS = dot(nViewPos, normalize(rawSunVec2.xyz));" in skybasic
    _assert_preprocessor_balanced(skybasic)

    # Then: only the non-End SUN_ANGLE chain gains the preset override and its baseline tweak define.
    angle_comment = "    // Thanks to SpacEagle17 and isuewo for the sun angle handling"
    pristine_end_start = pristine_common.index("    #ifdef END\n", pristine_common.index(angle_comment))
    pristine_non_end_start = pristine_common.index("    #else\n", pristine_end_start)
    common_end_start = common.index("    #ifdef END\n", common.index(angle_comment))
    common_non_end_start = common.index("    #else\n", common_end_start)
    assert common[common_end_start:common_non_end_start] == pristine_common[
        pristine_end_start:pristine_non_end_start
    ]
    assert "const float sunPathRotation = ADASTRA_SUN_ANGLE_OVERRIDE;" in common
    assert "#if ADASTRA_SUN_ANGLE_OVERRIDE == 0\n                #define PERPENDICULAR_TWEAKS" in common
    assert common.index("#if defined ADASTRA_PRESET", common_non_end_start) < common.index(
        "#elif SUN_ANGLE == -1",
        common_non_end_start,
    )
    _assert_preprocessor_balanced(common)

    # Then: Ad Astra's billboard program remains outside both the manifest target set and output mutations.
    assert all(op.target != skytextured_path.as_posix() for op in manifest.ops)
    assert (output / skytextured_path).read_bytes() == pristine_skytextured


def test_fog_and_vl(tmp_path: Path) -> None:
    # Given: a real pack copied and patched from the manifest.
    manifest = load_manifest(MANIFEST)
    output = tmp_path / "patched-pack"
    apply(PACK, manifest, output)
    fog_path = "shaders/lib/atmospherics/fog/mainFog.glsl"
    vl_path = "shaders/lib/atmospherics/volumetricLight/volumetricLight.glsl"
    fog = (output / fog_path).read_text(encoding="utf-8")
    volumetric_light = (output / vl_path).read_text(encoding="utf-8")

    # When: both preset-aware shader targets are structurally inspected.
    _assert_preprocessor_balanced(fog)
    _assert_preprocessor_balanced(volumetric_light)

    # Then: fog overrides are gated once each and preserve the original
    # Overworld, Nether, End, and cave-fog payloads verbatim.
    for macro in ("ADASTRA_SKY_HORIZON", "ADASTRA_FOG_COLOR", "ADASTRA_FOG_DENSITY_MULT"):
        assert fog.count(macro) == 1
    for branch in (
        "#if defined ADASTRA_PRESET\n"
        "                vec3 fogColorM = ADASTRA_SKY_HORIZON;\n"
        "                #define BORDER_FOG_DENSITY BORDER_FOG_DENSITY_OVERWORLD\n"
        "            #elif defined OVERWORLD",
        "#if defined ADASTRA_PRESET\n"
        "                vec3 fogColorM = ADASTRA_FOG_COLOR;\n"
        "            #elif defined OVERWORLD\n"
        "                vec3 fogColorM = GetAtmFogColor(altitudeFactorRaw, VdotS);",
        "#if defined ADASTRA_PRESET\n"
        "            atmFogMultVar *= ADASTRA_FOG_DENSITY_MULT;\n"
        "        #endif",
    ):
        assert fog.count(branch) == 1
    for original_line in (
        "vec3 fogColorM = GetSky(VdotU, VdotS, dither, true, false, isCustomSky, false);",
        "vec3 fogColorM = netherColor;",
        "vec3 fogColorM = endSkyColor;",
        "float fog = GetCaveFactor() * (0.9 - 0.9 * exp(- lViewPos * 0.015 * CAVE_FOG_DENSITY));",
        "vec3 atmFogColor = vec3(ATMOSPHERIC_FOG_R_NEW, ATMOSPHERIC_FOG_G_NEW, ATMOSPHERIC_FOG_B_NEW) * ATMOSPHERIC_FOG_I;",
    ):
        assert original_line in fog

    # Then: the Overworld scattering code remains intact and receives one
    # preset-gated multiplier at its branch entry.
    assert volumetric_light.count("ADASTRA_VL_MULT") == 1
    assert volumetric_light.count("float presetMult = ADASTRA_VL_MULT;") == 1
    assert volumetric_light.count("float presetMult = 1.0;") == 1
    assert volumetric_light.count("vlMult *= presetMult;") == 1
    assert "#if defined ADASTRA_PRESET\n            float presetMult = ADASTRA_VL_MULT;" in volumetric_light
    assert "#else\n            float presetMult = 1.0;\n        #endif\n        vlMult *= presetMult;" in volumetric_light
    for original_line in (
        "vec3 vlColor = lightColor;",
        "volumetricLight += stepResult;",
        "volumetricLight.rgb *= vlColor;",
        "#elif defined END\n        vec3 vlColorReducer = vec3(1.0);",
    ):
        assert original_line in volumetric_light


def _check_balance(text: str) -> list[str]:
    """Return diagnostics for malformed GLSL preprocessor nesting."""
    import re

    stack: list[tuple[str, int, bool]] = []
    diagnostics: list[str] = []
    directive_pattern = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b")
    for line_number, line in enumerate(text.splitlines(), start=1):
        match = directive_pattern.match(line)
        if match is None:
            continue
        directive = match.group(1)
        if directive in {"if", "ifdef", "ifndef"}:
            stack.append((directive, line_number, False))
        elif directive in {"elif", "else"}:
            if not stack:
                diagnostics.append(f"line {line_number}: {directive} without opening conditional")
            elif stack[-1][2]:
                diagnostics.append(f"line {line_number}: {directive} follows #else")
            elif directive == "else":
                opening, opening_line, _ = stack[-1]
                stack[-1] = (opening, opening_line, True)
        else:
            if not stack:
                diagnostics.append(f"line {line_number}: #endif without opening conditional")
            else:
                stack.pop()
    diagnostics.extend(
        f"line {line_number}: unterminated #{directive}"
        for directive, line_number, _ in stack
    )
    return diagnostics


def test_todo7_preset_branches_preserve_original_overworld_payload(tmp_path: Path) -> None:
    # Given: a real pack copied and patched from the manifest.
    output = tmp_path / "patched-pack"
    apply(PACK, load_manifest(MANIFEST), output)
    expected_payload = (
        ("shaders/lib/colors/skyColors.glsl", (
            "        vec3 noonUpSkyColor     = pow(skyColorM, vec3(2.9)) * "
            "(vec3(0.85, 0.92, 0.81) + rainFactor * nuscWeatherM);",
        )),
        ("shaders/lib/colors/lightAndAmbientColors.glsl", (
            "        vec3 lightColor   = mix(clearLightColor, rainLightColor, rainFactor);",
        )),
        ("shaders/lib/colors/colorMultipliers.glsl", (
            "            lightColorMult = mix(lightColorMult, dot(lightColorMult, vec3(0.33333)) * rainLightMult, rainFactor);",
        )),
    )
    sky_names = "skyColorTweaked skyColorM skyColorM2 noonUpSkyColor noonMiddleSkyColor noonDownSkyColor sunsetUpSkyColor sunsetMiddleSkyColor sunsetDownSkyColorP sunsetDownSkyColor dayUpSkyColor dayMiddleSkyColor dayDownSkyColor nightColFactor nightUpSkyColor nightMiddleSkyColor nightDownSkyColor".split()

    # When: each Todo 7 output file is inspected at its new branch split.
    for relative_path, original_lines in expected_payload:
        text = (output / relative_path).read_text(encoding="utf-8")
        assert text.count("#if defined ADASTRA_PRESET") == 1
        assert text.count("#elif defined OVERWORLD") == 1
        assert text.index("#if defined ADASTRA_PRESET") < text.index("#elif defined OVERWORLD")
        assert _check_balance(text) == []
        for original_line in original_lines:
            assert original_line in text
        preset = text.split("#elif defined OVERWORLD", 1)[0]
        if relative_path.endswith("skyColors.glsl"):
            assert all(f"vec3 {name}" in preset for name in sky_names)
        elif relative_path.endswith("lightAndAmbientColors.glsl"):
            light_preset = preset
            assert "ADASTRA_LIGHT_COLOR" in light_preset
            assert "ADASTRA_AMBIENT_DAY" in light_preset
            assert "ADASTRA_AMBIENT_NIGHT" in light_preset
            assert "sunVisibility2" in light_preset
            assert "noonFactor" in light_preset
            assert "vec3 ColorBeam" in light_preset
        else:
            assert "lightColorMult = vec3(ADASTRA_LIGHT_MULT);" in preset
