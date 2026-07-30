# shaders.properties Audit Record

## 1. Directive Inventory
The following table shows the world-qualified directives from `shaders.properties` that control program execution, together with the counterparts generated for the six Ad Astra custom folders (`world_moon`, `world_mars`, `world_venus`, `world_mercury`, `world_glacio`, `world_orbit`).

| Line | Directive | Program | World | Enclosing Condition | Action Taken |
|---|---|---|---|---|---|
| 238 | `program.world0/shadow.enabled=false` | `shadow` | `world0` | `#if SHADOW_QUALITY == -1` | 6 conditional counterparts added |
| 239 | `program.world-1/shadow.enabled=false` | `shadow` | `world-1` | `#if SHADOW_QUALITY == -1` | no counterpart — covered by world0-anchored block |
| 240 | `program.world1/shadow.enabled=false` | `shadow` | `world1` | `#if SHADOW_QUALITY == -1` | no counterpart — covered by world0-anchored block |
| 243 | `program.world0/composite7.enabled=false` | `composite7` | `world0` | `#if FXAA_DEFINE == -1 || FXAA_STRENGTH == -1` | 6 conditional counterparts added |
| 244 | `program.world-1/composite7.enabled=false` | `composite7` | `world-1` | `#if FXAA_DEFINE == -1 || FXAA_STRENGTH == -1` | no counterpart — covered by world0-anchored block |
| 245 | `program.world1/composite7.enabled=false` | `composite7` | `world1` | `#if FXAA_DEFINE == -1 || FXAA_STRENGTH == -1` | no counterpart — covered by world0-anchored block |
| 248 | `program.world0/shadowcomp.enabled=false` | `shadowcomp` | `world0` | `#if COLORED_LIGHTING == 0` | 6 conditional counterparts added |
| 249 | `program.world-1/shadowcomp.enabled=false` | `shadowcomp` | `world-1` | `#if COLORED_LIGHTING == 0` | no counterpart — covered by world0-anchored block |
| 250 | `program.world1/shadowcomp.enabled=false` | `shadowcomp` | `world1` | `#if COLORED_LIGHTING == 0` | no counterpart — covered by world0-anchored block |
| 253 | `program.world1/prepare.enabled=false` | `prepare` | `world1` | `#if (END_CRYSTAL_VORTEX == 0 && DRAGON_DEATH_EFFECT == 0) || !defined IS_IRIS || defined MC_OS_MAC` | no counterpart — legacy world1-only block |
| 256 | `program.world0/prepare.enabled=false` | `prepare` | `world0` | `#if !defined END_PORTAL_BEAM || !defined IS_IRIS || defined MC_OS_MAC` | 6 unconditional prepare disables added instead |
| 259 | `program.world0/composite8.enabled=false` | `composite8` | `world0` | `#ifndef RENKO_CUT` | 6 conditional counterparts added |
| 260 | `program.world-1/composite8.enabled=false` | `composite8` | `world-1` | `#ifndef RENKO_CUT` | no counterpart — covered by world0-anchored block |
| 261 | `program.world1/composite8.enabled=false` | `composite8` | `world1` | `#ifndef RENKO_CUT` | no counterpart — covered by world0-anchored block |
| 264 | `program.world0/composite9.enabled=false` | `composite9` | `world0` | `#if LONG_EXPOSURE == 0` | 6 conditional counterparts added |
| 265 | `program.world-1/composite9.enabled=false` | `composite9` | `world-1` | `#if LONG_EXPOSURE == 0` | no counterpart — covered by world0-anchored block |
| 266 | `program.world1/composite9.enabled=false` | `composite9` | `world1` | `#if LONG_EXPOSURE == 0` | no counterpart — covered by world0-anchored block |
| 323 | `program.world0/gbuffers_voxels.enabled=false` | `gbuffers_voxels` | `world0` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | 6 conditional counterparts added |
| 324 | `program.world-1/gbuffers_voxels.enabled=false` | `gbuffers_voxels` | `world-1` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | no counterpart — covered by world0-anchored block |
| 325 | `program.world1/gbuffers_voxels.enabled=false` | `gbuffers_voxels` | `world1` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | no counterpart — covered by world0-anchored block |
| 326 | `program.world0/shadow_voxels.enabled=false` | `shadow_voxels` | `world0` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | 6 conditional counterparts added |
| 327 | `program.world-1/shadow_voxels.enabled=false` | `shadow_voxels` | `world-1` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | no counterpart — covered by world0-anchored block |
| 328 | `program.world1/shadow_voxels.enabled=false` | `shadow_voxels` | `world1` | `#if defined PHOTONICS && PHOTONICS_VERSION >= 301 && PHOTONICS_LIGHTING_MODE > 0 && !defined MC_OS_MAC && defined IS_IRIS` | no counterpart — covered by world0-anchored block |

## 2. Findings and Decisions

### Finding A: The custom-folder directive-binding question (STATUS: OPEN)
It is currently unverified in-game whether Iris matches `program.world_<custom_name>/...` program directives to custom folders that do not follow the standard numeric naming pattern (such as `world_moon`, `world_mars`, etc.). The patcher writes these counterpart lines defensively. If Iris honors them, correctness is preserved. If Iris ignores them, they are harmless. This remains an OPEN status item awaiting in-game confirmation.

### Finding B: The `a123` Upstream Anomaly Decision
In the pristine pack, the file `shaders/world0/gbuffers_block_translucent.fsh` uses a non-standard preprocessor define `#define a123` at line 6, whereas `world-1` and `world1` wrappers use `#define GBUFFERS_BLOCK_TRANSLUCENT`. To maintain byte-for-byte fidelity with proven wrappers, the patcher copies this define verbatim to all generated wrapper clones.

### Finding C: The Iris No-Fallback Behavior
Per `ShaderPack.java` lines 573, 585 in the Iris repository, the shaderpack loader does not merge or fall back to files in the root `shaders/` directory when a dimension-specific override folder exists. Instead, the loader acts as if the overrides directory contains a completely distinct set of programs. Consequently, the patcher copies all 88 files from `world0` to the new custom folders.

### Finding D: The sunPathRotation-per-ProgramSet Residual Unknown
In `shaders/lib/common.glsl`, the variable `sunPathRotation` is defined as a compile-time constant. Because the six custom dimension folders act as separate ProgramSets in Iris, the patcher overrides this constant per folder using `#if defined ADASTRA_PRESET` blocks. The residual unknown is whether Iris's parser reads and binds `sunPathRotation` per ProgramSet for shadow calculations correctly.

### Finding E: Photonics and Palettes Recon
A codebase search was conducted across `shaders/photonics/` and `shaders/palettes/` to identify any dimension-gating logic targeting `OVERWORLD`, `NETHER`, or `END`.
- In `shaders/photonics/modifiers/light_modifier.glsl` at line 113, the string `End Rod in the End dimension` is present only in a comment. No active preprocessor dimension-gating blocks or conditional paths were found.
- The palettes folder consists entirely of static lookup tables and contains no active dimension-gating logic.
Therefore, no dimension-specific modifications are required inside these directories.
