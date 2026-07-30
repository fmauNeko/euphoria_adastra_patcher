# Ad Astra Shader Presets — In-Game Manual QA Checklist

This document details the manual checklist that a human must perform to verify the correctness of the custom dimension presets in-game.

## 1. Shader Reload Instructions
To apply changes or verify shader reload behavior in-game:
- Press `F3 + R` to reload the shader pack.
- Alternatively, go to `Options` -> `Video Settings` -> `Shader Packs`, select another shader pack, and re-select this pack to force a full Iris reload.

## 2. Teleport Commands and Visual Verification
For each of the 11 `ad_astra:` dimensions, run the corresponding teleport command and confirm the expected visuals.

### Moon
- Teleport: `/execute in ad_astra:moon run tp @s 0 100 0`
- Expected Visuals: Black sky dome, daytime stars active, Earth billboard visible, no clouds, and no fog.

### Earth Orbit
- Teleport: `/execute in ad_astra:earth_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, bright stars visible, Earth/space environment billboards, and no atmospheric fog.

### Moon Orbit
- Teleport: `/execute in ad_astra:moon_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, bright stars visible, Moon/space environment billboards, and no atmospheric fog.

### Mars
- Teleport: `/execute in ad_astra:mars run tp @s 0 100 0`
- Expected Visuals: Ochre dust haze sky.
- Verification Check: Mars sun path visibly tilted ~25 degrees vs Overworld. Verify the sunset is blue-tinted near the sun disc (reverse Rayleigh scattering).

### Mars Orbit
- Teleport: `/execute in ad_astra:mars_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, stars visible, Mars planet billboard, and no atmospheric fog.

### Venus
- Teleport: `/execute in ad_astra:venus run tp @s 0 100 0`
- Expected Visuals: Orange overcast sky, dense orange fog, no stars, no rain, and no visible sun disc (only a faint sun glow).

### Venus Orbit
- Teleport: `/execute in ad_astra:venus_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, stars visible, Venus planet billboard, and no atmospheric fog.

### Mercury
- Teleport: `/execute in ad_astra:mercury run tp @s 0 100 0`
- Expected Visuals: Harsh bright sunlight, black sky dome, daytime stars visible, and no atmospheric fog.
- Verification Check: Sun disc visibly ~2.6x larger than in the Overworld.

### Mercury Orbit
- Teleport: `/execute in ad_astra:mercury_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, stars visible, Mercury planet billboard, and no atmospheric fog.

### Glacio
- Teleport: `/execute in ad_astra:glacio run tp @s 0 100 0`
- Expected Visuals: Cool pale blue sky, default cold fog, snow weather active, and aurora visible at night.

### Glacio Orbit
- Teleport: `/execute in ad_astra:glacio_orbit run tp @s 0 100 0`
- Expected Visuals: Black sky dome, stars visible, Glacio planet billboard, and no atmospheric fog.

## 3. Settings-Interaction Checks

This check validates the counterparts added to `shaders.properties` in todo 16.
- **SHADOW_QUALITY/COLORED_LIGHTING settings-interaction check**: Set `SHADOW_QUALITY=-1` in the shader options. Confirm that shadow passes are disabled inside the custom folders (they must not re-enable). Set `COLORED_LIGHTING=0` (disabled) and verify that shadowcomp passes are also disabled and do not re-enable.

## 4. Defect Triage Table

If any rendering errors or bugs are encountered, use this table to narrow down the cause:

| Symptom | Likely Operation Family | File to Check |
|---|---|---|
| Black sky gradient has color | Sky Colors | `shaders/lib/colors/skyColors.glsl` |
| Shadows are casting on Moon/Mercury/Orbit | Directive Counterparts / Shadow Quality | `shaders/shaders.properties` or `shaders/lib/shaderSettings/adAstraPresets.glsl` |
| Volumetric light/fog beams visible in vacuum | Volumetric Light | `shaders/lib/atmospherics/volumetricLight/volumetricLight.glsl` |
| Weather precipitation renders on Moon | Weather / Precipitation | `shaders/program/gbuffers_weather.glsl` |
| Sun disc size is incorrect | Sun Disc Size | `shaders/program/gbuffers_skybasic.glsl` |
| Sun path is not tilted on Mars | Sun Angle Override | `shaders/lib/common.glsl` |
| Rain/clouds visible on Venus | Weather / Clouds | `shaders/lib/atmospherics/clouds/mainClouds.glsl` |
