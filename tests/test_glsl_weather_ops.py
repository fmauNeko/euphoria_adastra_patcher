from __future__ import annotations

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


def test_weather_gates(tmp_path: Path) -> None:
    # Given: the real pack and the five manifest operations for atmospheric effects.
    manifest = load_manifest(MANIFEST)
    expected = {
        "gate-adastra-weather": (
            "shaders/program/gbuffers_weather.glsl",
            "#if defined ADASTRA_PRESET && (ADASTRA_WEATHER_RAIN_ENABLED == 0 || ADASTRA_WEATHER_SNOW_ENABLED == 0)",
            "    if (color.r + color.g < 1.5) color.a *= rainTexOpacity;\n    else color.a *= snowTexOpacity;",
        ),
        "gate-adastra-clouds": (
            "shaders/lib/atmospherics/clouds/mainClouds.glsl",
            "#if defined ADASTRA_PRESET && ADASTRA_CLOUDS_ENABLED == 0",
            "    vec4 clouds = vec4(0.0);",
        ),
        "gate-adastra-aurora": (
            "shaders/lib/atmospherics/auroraBorealisVisibility.glsl",
            "#if defined ADASTRA_PRESET && ADASTRA_AURORA_ENABLED == 0",
            "    float visibility = sqrt1(clamp01(mix(1.0, VdotU, VdotUAmount) * (AURORA_DRAW_DISTANCE * 1.125 + 0.75) - 0.225)) - sunVisibility - maxBlindnessDarkness;",
        ),
        "gate-adastra-rainbow": (
            "shaders/lib/atmospherics/rainbow.glsl",
            "#if defined ADASTRA_PRESET && ADASTRA_RAINBOW_ENABLED == 0",
            "    vec3 rainbow = vec3(0.0);",
        ),
        "gate-adastra-nebula": (
            "shaders/lib/atmospherics/nightNebula.glsl",
            "#if defined ADASTRA_PRESET && ADASTRA_NEBULA_ENABLED == 0",
            "vec3 GetNightNebula(vec3 viewPos, float VdotU, float VdotS) {",
        ),
    }

    # When: the manifest is applied to an isolated copy of the pristine pack.
    output = tmp_path / "patched-pack"
    apply(PACK, manifest, output)

    # Then: each gate is represented by one insert op, is balanced, and preserves its source anchor.
    gate_ops = [op for op in manifest.ops if op.id in expected]
    assert len(gate_ops) == len(expected)
    assert all(isinstance(op, InsertAfterOp) for op in gate_ops)
    for op_id, (target, gate, original) in expected.items():
        op = manifest[op_id]
        assert isinstance(op, InsertAfterOp)
        assert op.target == target
        source = (output / target).read_text(encoding="utf-8")
        assert source.count(gate) == 1
        assert source.count(original) == 1
        _assert_preprocessor_balanced(source)


def test_cloudless_presets_skip_cloud_shadow_sampling(tmp_path: Path) -> None:
    # Given: the shared manifest and pristine cloud-shadow consumer.
    manifest = load_manifest(MANIFEST)
    output = tmp_path / "patched-pack"

    # When: the manifest is applied to an isolated pack copy.
    apply(PACK, manifest, output)
    target = "shaders/lib/lighting/cloudShadows.glsl"
    cloud_shadows = (output / target).read_text(encoding="utf-8")
    presets = (output / "shaders/lib/shaderSettings/adAstraPresets.glsl").read_text(
        encoding="utf-8",
    )

    # Then: cloudless presets return before cloud sampling, while Glacio keeps clouds enabled.
    gate = (
        "#if defined ADASTRA_PRESET && ADASTRA_CLOUDS_ENABLED == 0\n"
        "            return 1.0;\n"
        "        #endif"
    )
    assert cloud_shadows.count(gate) == 1
    assert cloud_shadows.index(gate) < cloud_shadows.index("float cloudShadow = 1.0;")
    assert cloud_shadows.index(gate) < cloud_shadows.index("texture2D(")
    glacio = presets[
        presets.index("#elif defined DIM_ADASTRA_GLACIO") :
        presets.index("#elif defined DIM_ADASTRA_ORBIT")
    ]
    assert "#define ADASTRA_CLOUDS_ENABLED 1" in glacio
    op = manifest["gate-adastra-cloud-shadows"]
    assert isinstance(op, InsertAfterOp)
    assert op.target == target
    _assert_preprocessor_balanced(cloud_shadows)


def test_weather_side_channels_respect_preset_precipitation(tmp_path: Path) -> None:
    # Given: preset dimensions can disable rain independently from snow.
    manifest = load_manifest(MANIFEST)
    output = tmp_path / "patched-pack"

    # When: the manifest is applied to all weather consumers.
    apply(PACK, manifest, output)
    common = (output / "shaders/lib/common.glsl").read_text(encoding="utf-8")
    terrain = (output / "shaders/program/gbuffers_terrain.glsl").read_text(encoding="utf-8")
    water = (
        output / "shaders/lib/materials/specificMaterials/translucents/water.glsl"
    ).read_text(encoding="utf-8")

    # Then: fully dry presets neutralize weather scalars and rainless presets skip puddles.
    dry_gate = (
        "#if defined ADASTRA_PRESET && ADASTRA_WEATHER_RAIN_ENABLED == 0 && "
        "ADASTRA_WEATHER_SNOW_ENABLED == 0\n"
        "        #define rainFactor 0.0\n"
        "        #define rainFactor2 0.0\n"
        "        #define wetness 0.0\n"
        "        #define inRainy 0.0\n"
        "        #define rainStrength 0.0\n"
        "        #define rainFactorDynamic 0.0\n"
        "        #define wetnessDynamic 0.0\n"
        "        #define rainStrengthDynamic 0.0\n"
        "        #define invRainFactor 1.0\n"
        "        #define invRainFactorDynamic 1.0\n"
        "    #endif"
    )
    assert common.count(dry_gate) == 1
    assert common.index(dry_gate) > common.index(
        "float invRainFactorDynamic = 1.0 - rainFactorDynamic;",
    )
    assert (
        "#if RAIN_PUDDLES >= 1 && defined OVERWORLD && "
        "(!defined ADASTRA_PRESET || ADASTRA_WEATHER_RAIN_ENABLED != 0)"
    ) in terrain
    assert (
        "#if defined ADASTRA_PRESET && ADASTRA_WEATHER_RAIN_ENABLED == 0\n"
        "                float pNormalMult = 0.0;"
    ) in water
    for source in (common, terrain, water):
        _assert_preprocessor_balanced(source)
