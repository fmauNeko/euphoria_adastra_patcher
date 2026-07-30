# Physical Derivation Record (Ad Astra Dimension Presets)

This document maps physical quantities and astronomical data to shader constants in the patched Complementary Reimagined shaderpack.

> **Source of Truth Order:**
> `adAstraPresets.glsl` (runtime) > `SCIENCE.md` (derivation) > plan table (historical)

---

## Moon

### Astronomical Constants
- **Solar Irradiance:** $1.0\times$ Earth's ($1361 \text{ W/m}^2$). Solar constant at $1\text{ AU}$ is identical to Earth's.
  - *Source:* [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)
- **Sun Angular Diameter:** $0.53^\circ$ (same as Earth, $1.0\times$).
  - *Source:* [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)
- **Axial Tilt:** $1.54^\circ$ ($0$ in shader setting SUN_ANGLE).
  - *Source:* [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)
- **Atmospheric Composition:** None (Vacuum).
  - *Source:* [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $1361 \text{ W/m}^2$ | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_LIGHT_MULT` | `1.15` | Slightly increased to emphasize harsh sunlight on low-albedo surface. |
| Light Color | $5778\text{ K}$ (White solar spectrum) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_LIGHT_COLOR` | `vec3(1.0, 0.98, 0.95)` | White harsh direct sun. |
| Ambient Light (Day) | Earthshine / Space background | [NASA Earthshine Project](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_AMBIENT_DAY` | `vec3(0.08, 0.085, 0.09)` | Tempered floor to allow visibility of shadowed terrain. |
| Ambient Light (Night) | Earthshine floor | [NASA Earthshine Project](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.04, 0.05, 0.07)` | Playability floor with slight cool earthshine cast. |
| Sky Color Up (Day) | Vacuum (Black) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SKY_UP` | `vec3(0.0)` | No Rayleigh scattering due to lack of atmosphere. |
| Sky Color Mid (Day) | Vacuum (Black) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SKY_MID` | `vec3(0.0)` | No Rayleigh scattering. |
| Sky Color Horizon (Day) | Vacuum (Black) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SKY_HORIZON` | `vec3(0.0)` | No Rayleigh scattering. |
| Sunset Tint | Vacuum (No sunset) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SUNSET_TINT` | `vec3(0.0)` | No atmosphere to filter light at horizon. |
| Sun Angular Size | $0.53^\circ$ | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SUN_SIZE_MULT` | `1.0` | $1.0\times$ Earth's angular diameter. |
| Sun Visibility | Visible | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SUN_VISIBLE` | `1` | Sun is directly visible. |
| Sun Glare | High contrast | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SUN_GLARE_MULT` | `1.0` | Unattenuated solar glare. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | Prevent rendering standard moon phase billboard; Mod renders Earth. |
| Stars (Daylight) | Visible in day | [NASA Apollo Imagery](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_STARS_DAYLIGHT` | `1` | Stars are visible during the day due to vacuum. |
| Stars Quantity | $13000$ stars (mod) | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_STAR_AMOUNT_OFFSET` | `2` | Max stars density. |
| Stars Brightness | High contrast | [NASA Apollo Imagery](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `1.5` | Elevated star brightness. |
| Fog Color | Vacuum (Black) | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_FOG_COLOR` | `vec3(0.0)` | Zero scattering. |
| Fog Density | $0$ | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_FOG_DENSITY_MULT` | `0.0` | Disabled. |
| Clouds | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_CLOUDS_ENABLED` | `0` | No water vapor or clouds. |
| Rain Visuals | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | No precipitation. |
| Snow Visuals | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_WEATHER_SNOW_ENABLED` | `0` | No precipitation. |
| Volumetric Light | $0$ | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_VL_MULT` | `0.0` | No volumetric scattering in vacuum. |
| Aurora | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_AURORA_ENABLED` | `0` | No atmosphere/magnetic field for auroras. |
| Rainbow | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_RAINBOW_ENABLED` | `0` | No rain. |
| Nebula | Disabled | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_NEBULA_ENABLED` | `0` | Space background handles astronomical assets. |
| Axial Tilt Override | $1.54^\circ$ | [NASA Lunar Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `0` | Tilt normalized to $0$. |

### Tempering deviations
- **Daylight Ambient Floor:** Direct sunlight on low-albedo surface ($0.12$) yields low diffuse illumination. We tempered `ADASTRA_AMBIENT_DAY` to `vec3(0.08, 0.085, 0.09)` to keep shadows playable instead of absolute blackness.
- **Nighttime Ambient Floor:** `ADASTRA_AMBIENT_NIGHT` set to `vec3(0.04, 0.05, 0.07)` to ensure gameplay is possible under starlight and earthshine.

### Mod-facts
- **Day Length:** Informational only. Ad Astra mod configures the actual day/night cycle timing. The shader only modifies visual properties during the cycle.
- **Sky Billboards:** Mod renders the Earth billboard via `ModSkyRenderer`. Custom shader moon is disabled (`ADASTRA_MOON_VISIBLE 0`).

---

## Mercury

### Astronomical Constants
- **Solar Irradiance:** $6.67\times$ Earth's ($9083 \text{ W/m}^2$).
  - *Source:* [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html)
- **Sun Angular Diameter:** $1.38^\circ$ ($2.6\times$ Earth).
  - *Source:* [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html)
- **Axial Tilt:** $0.034^\circ$ ($0$ in shader setting SUN_ANGLE).
  - *Source:* [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html)
- **Atmospheric Composition:** Exosphere (Vacuum).
  - *Source:* [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $9083 \text{ W/m}^2$ | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_LIGHT_MULT` | `3.2` | Pushed into high-dynamic range but compressed below $6.67$ to avoid screen burnout. |
| Light Color | $5778\text{ K}$ (Solar spectrum) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_LIGHT_COLOR` | `vec3(1.0, 0.97, 0.93)` | Bright white direct sun. |
| Ambient Light (Day) | Shadow contrast | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_AMBIENT_DAY` | `vec3(0.10, 0.095, 0.09)` | High daylight ambient floor to balance high irradiance contrast. |
| Ambient Light (Night) | Starlight floor | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.03, 0.03, 0.035)` | Floor set to allow minimal night navigation. |
| Sky Color Up (Day) | Vacuum (Black) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SKY_UP` | `vec3(0.0)` | No Rayleigh scattering. |
| Sky Color Mid (Day) | Vacuum (Black) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SKY_MID` | `vec3(0.0)` | No Rayleigh scattering. |
| Sky Color Horizon (Day) | Vacuum (Black) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SKY_HORIZON` | `vec3(0.0)` | No Rayleigh scattering. |
| Sunset Tint | Vacuum (No sunset) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SUNSET_TINT` | `vec3(0.0)` | No sunset colors. |
| Sun Angular Size | $1.38^\circ$ | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SUN_SIZE_MULT` | `2.6` | $2.6\times$ Earth's diameter. |
| Sun Visibility | Visible | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SUN_VISIBLE` | `1` | Sun directly visible. |
| Sun Glare | High contrast | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SUN_GLARE_MULT` | `1.0` | Maximum glare due to proximity. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | No moon rendering. |
| Stars (Daylight) | Visible in day | [NASA Apollo Imagery](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_STARS_DAYLIGHT` | `1` | Stars visible at all times. |
| Stars Quantity | $9000$ stars (mod) | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_STAR_AMOUNT_OFFSET` | `2` | High star density. |
| Stars Brightness | High contrast | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `1.5` | Elevated star brightness. |
| Fog Color | Vacuum (Black) | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_FOG_COLOR` | `vec3(0.0)` | No scattering. |
| Fog Density | $0$ | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_FOG_DENSITY_MULT` | `0.0` | Disabled. |
| Clouds | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_CLOUDS_ENABLED` | `0` | No clouds. |
| Rain Visuals | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | No weather. |
| Snow Visuals | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_WEATHER_SNOW_ENABLED` | `0` | No weather. |
| Volumetric Light | $0$ | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_VL_MULT` | `0.0` | No scattering. |
| Aurora | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_AURORA_ENABLED` | `0` | No atmosphere. |
| Rainbow | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_RAINBOW_ENABLED` | `0` | No rain. |
| Nebula | Disabled | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_NEBULA_ENABLED` | `0` | Space background handles stars. |
| Axial Tilt Override | $0.034^\circ$ | [NASA Mercury Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/mercuryfact.html) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `0` | Sun angle normalized to $0$. |

### Tempering deviations
- **Sunlight Compression:** True physical irradiance is $6.67\times$ Earth's. We compressed `ADASTRA_LIGHT_MULT` to `3.2` to prevent blinding whiteout of the shader pipeline's tonemapping curves.

### Mod-facts
- **Day Length:** Controlled entirely by the Ad Astra mod, not the shader.
- **Sky Billboards:** Preset disables shader moon (`ADASTRA_MOON_VISIBLE 0`).

---

## Mars

### Astronomical Constants
- **Solar Irradiance:** $0.431\times$ Earth's ($586.2 \text{ W/m}^2$).
  - *Source:* [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html)
- **Sun Angular Diameter:** $0.35^\circ$ ($0.63\times$ Earth).
  - *Source:* [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html)
- **Axial Tilt:** $25.19^\circ$ ($25$ in shader setting SUN_ANGLE).
  - *Source:* [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html)
- **Atmosphere:** Thin carbon dioxide with suspended dust.
  - *Source:* [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html)
- **Sunset Color:** Reverse Rayleigh scattering (blue sunset).
  - *Source:* [NASA Mars Pathfinder Photometry](https://mars.nasa.gov/MPF/science/lps.html)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $586.2 \text{ W/m}^2$ | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_LIGHT_MULT` | `0.55` | Tempered upward from $0.431$ to maintain visibility in thin atmosphere. |
| Light Color | $5778\text{ K}$ (Atmospheric dust filter) | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_LIGHT_COLOR` | `vec3(1.0, 0.95, 0.85)` | Warm light, slightly yellow-red. |
| Ambient Light (Day) | Dust-scattered light (Butterscotch) | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_AMBIENT_DAY` | `vec3(0.55, 0.42, 0.28)` | Warm ochre sky-derived ambient. |
| Ambient Light (Night) | Dark grey floor | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.03)` | Ochre-grey darkness floor. |
| Sky Color Up (Day) | Butterscotch (Dust scattering) | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_SKY_UP` | `vec3(0.55, 0.42, 0.28)` | Upward ochre ramp. |
| Sky Color Mid (Day) | Butterscotch (Dust scattering) | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_SKY_MID` | `vec3(0.65, 0.48, 0.30)` | Mid sky ochre ramp. |
| Sky Color Horizon (Day) | Butterscotch (Dust scattering) | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_SKY_HORIZON` | `vec3(0.75, 0.56, 0.34)` | Horizon ochre ramp. |
| Sunset Tint | Cool blue near sun | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_SUNSET_TINT` | `vec3(0.35, 0.42, 0.55)` | Reverse scattering due to forward scattering of Martian dust. |
| Sun Angular Size | $0.35^\circ$ | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_SUN_SIZE_MULT` | `0.63` | $0.63\times$ Earth's diameter. |
| Sun Visibility | Visible | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_SUN_VISIBLE` | `1` | Sun is visible. |
| Sun Glare | Attenuated | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_SUN_GLARE_MULT` | `1.0` | Standard solar glare. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | Mod handles Phobos and Deimos billboards. |
| Stars (Daylight) | Hidden during day | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_STARS_DAYLIGHT` | `0` | Atmosphere filters stars in daytime. |
| Stars Quantity | Standard ($1500$) | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_STAR_AMOUNT_OFFSET` | `1` | Slightly increased density. |
| Stars Brightness | Clear night sky | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `1.0` | Standard brightness. |
| Fog Color | Ochre dust | [NASA Pathfinder Science](https://mars.nasa.gov/MPF/science/lps.html) | `ADASTRA_FOG_COLOR` | `vec3(0.66, 0.47, 0.30)` | Matches horizon color. |
| Fog Density | Moderate | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_FOG_DENSITY_MULT` | `1.0` | Visible dust haze. |
| Clouds | Disabled | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_CLOUDS_ENABLED` | `0` | Omit thin ice-crystal cirrus. |
| Rain Visuals | Disabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | Liquid precipitation is impossible. |
| Snow Visuals | Enabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_WEATHER_SNOW_ENABLED` | `1` | CO2 and H2O snow is allowed at poles. |
| Volumetric Light | Reduced | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_VL_MULT` | `0.5` | Dust scattering shafts. |
| Aurora | Disabled | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_AURORA_ENABLED` | `0` | No global magnetosphere. |
| Rainbow | Disabled | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_RAINBOW_ENABLED` | `0` | No liquid rain. |
| Nebula | Disabled | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_NEBULA_ENABLED` | `0` | Standard night. |
| Axial Tilt Override | $25.19^\circ$ | [NASA Mars Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `25` | Shader path matches tilted axis. |

### Tempering deviations
- **Irradiance Boosting:** Standard physical irradiance is $0.431$. `ADASTRA_LIGHT_MULT` is bumped to `0.55` to keep the game bright enough to play comfortably.

### Mod-facts
- **Polar Caps Snow:** Ad Astra's `mars_polar_caps` biome allows precipitation mod-side. Shader snow is enabled (`ADASTRA_WEATHER_SNOW_ENABLED 1`).
- **Axial Tilt:** SUN_ANGLE set to 25 to match Mars's tilt.

---

## Venus

### Astronomical Constants
- **Solar Irradiance:** $\sim0.02\times$ Earth's at surface due to thick cloud deck.
  - *Source:* [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html)
- **Sun Angular Diameter:** $0.73^\circ$ (obscured by clouds).
  - *Source:* [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html)
- **Axial Tilt:** $177.3^\circ$ ($0$ in shader setting SUN_ANGLE).
  - *Source:* [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html)
- **Surface Atmosphere:** Dense orange/sulfuric acid overcast. $\sim 2\text{-}3\text{ km}$ visibility.
  - *Source:* [Soviet Venera 9/10/13 Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $\approx 27\text{ W/m}^2$ (Diffuse only) | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_LIGHT_MULT` | `0.0` | No direct shadow-casting sunlight reaches surface. |
| Light Color | Sulfuric haze filtered | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_LIGHT_COLOR` | `vec3(0.18, 0.12, 0.06)` | Warm amber soft diffuse light. |
| Ambient Light (Day) | Orange/amber scattering | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_AMBIENT_DAY` | `vec3(0.55, 0.38, 0.18)` | Dense amber ambient. |
| Ambient Light (Night) | Complete darkness | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.03, 0.02, 0.015)` | Playable dark orange-grey floor. |
| Sky Color Up (Day) | Orange-yellow dense fog | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_SKY_UP` | `vec3(0.75, 0.48, 0.20)` | Deep orange upper sky. |
| Sky Color Mid (Day) | Orange-yellow dense fog | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_SKY_MID` | `vec3(0.85, 0.55, 0.22)` | Deep orange mid sky. |
| Sky Color Horizon (Day) | Orange-yellow dense fog | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_SKY_HORIZON` | `vec3(0.90, 0.60, 0.25)` | Deep orange horizon. |
| Sunset Tint | Cloud covered | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_SUNSET_TINT` | `vec3(0.0)` | No sunset colors visible. |
| Sun Angular Size | Hidden by clouds | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_SUN_SIZE_MULT` | `1.0` | Standard disc size. |
| Sun Visibility | Obscured ($0$) | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_SUN_VISIBLE` | `0` | Sun disc is hidden. |
| Sun Glare | Scattered glow | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_SUN_GLARE_MULT` | `0.15` | Faint glare mult to simulate scattering through thick cloud layer. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | Obscured. |
| Stars (Daylight) | Obscured ($0$) | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_STARS_DAYLIGHT` | `0` | Obscured. |
| Stars Quantity | $0$ | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_STAR_AMOUNT_OFFSET` | `0` | Obscured. |
| Stars Brightness | $0$ | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `0.0` | Obscured. |
| Fog Color | Dense orange | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_FOG_COLOR` | `vec3(0.80, 0.50, 0.20)` | Matches horizon. |
| Fog Density | Ultra dense | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_FOG_DENSITY_MULT` | `2.5` | Simulates $2\text{-}3 \text{ km}$ visibility. |
| Clouds | Disabled | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_CLOUDS_ENABLED` | `0` | Overcast sky is rendered via fog and sky color. |
| Rain Visuals | Disabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | Acid rain evaporates at high altitude (virga). |
| Snow Visuals | Disabled | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_WEATHER_SNOW_ENABLED` | `0` | No snow. |
| Volumetric Light | $0$ | [Soviet Venera Photometry](https://nssdc.gsfc.nasa.gov/planetary/venera.html) | `ADASTRA_VL_MULT` | `0.0` | Scattered light is isotropic; no directional rays. |
| Aurora | Disabled | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_AURORA_ENABLED` | `0` | No magnetosphere. |
| Rainbow | Disabled | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_RAINBOW_ENABLED` | `0` | No water rain. |
| Nebula | Disabled | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_NEBULA_ENABLED` | `0` | Hidden. |
| Axial Tilt Override | $177.3^\circ$ | [NASA Venus Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/venusfact.html) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `0` | Normal rotation path. |

### Tempering deviations
- **Visibility Floors:** Physically, Venus is extremely dark due to thick cloud layer. We tempered `ADASTRA_AMBIENT_DAY` to `vec3(0.55, 0.38, 0.18)` and `ADASTRA_LIGHT_COLOR` to `vec3(0.18, 0.12, 0.06)` to create an orange overcast glow rather than pitch blackness.
- **Faint Sun Glare:** `ADASTRA_SUN_GLARE_MULT` is set to `0.15` to represent diffuse sun glow through clouds instead of total occlusion.

### Mod-facts
- **Precipitation:** Venus biome rains mod-side, but sulfuric acid virga evaporates before reaching the surface. Rain is disabled shader-side (`ADASTRA_WEATHER_RAIN_ENABLED 0`).

---

## Glacio

### Astronomical Constants
- **Orbit System:** Proxima Centauri b (Exoplanet).
  - *Source:* [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/)
- **Solar Irradiance:** $\sim0.65\times$ Earth's (Red dwarf host star).
  - *Source:* [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106)
- **Sun Angular Diameter:** $1.7^\circ$ ($3.2\times$ Earth's, Proxima Centauri has radius $0.154 \text{ R}_\odot$ and orbit is $0.0485\text{ AU}$).
  - *Source:* [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106)
- **Parent Star Color:** $3042\text{ K}$ (Red dwarf spectrum, M-type).
  - *Source:* [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $\approx 885 \text{ W/m}^2$ | [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106) | `ADASTRA_LIGHT_MULT` | `0.75` | Slightly elevated from $0.65$ to compensate for M-dwarf spectrum dimness. |
| Light Color | $3042\text{ K}$ spectrum | [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106) | `ADASTRA_LIGHT_COLOR` | `vec3(1.0, 0.62, 0.38)` | Deep orange-red light. |
| Ambient Light (Day) | Cool blue scatter (Snow reflection) | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_AMBIENT_DAY` | `vec3(0.30, 0.36, 0.48)` | Cool pale ambient. |
| Ambient Light (Night) | Snow-lit floor | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.04, 0.05, 0.07)` | Playable snow-lit blue floor. |
| Sky Color Up (Day) | Cool blue-grey | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_SKY_UP` | `vec3(0.30, 0.36, 0.48)` | Cool pale sky. |
| Sky Color Mid (Day) | Cool blue-grey | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_SKY_MID` | `vec3(0.42, 0.44, 0.52)` | Cool mid sky. |
| Sky Color Horizon (Day) | Cool blue-grey | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_SKY_HORIZON` | `vec3(0.60, 0.50, 0.46)` | Cool horizon. |
| Sunset Tint | Red dwarf sunset | [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106) | `ADASTRA_SUNSET_TINT` | `vec3(0.55, 0.25, 0.15)` | Deep crimson red sunset. |
| Sun Angular Size | $1.7^\circ$ | [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106) | `ADASTRA_SUN_SIZE_MULT` | `3.2` | $3.2\times$ Earth's diameter. |
| Sun Visibility | Visible | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_SUN_VISIBLE` | `1` | Sun is visible. |
| Sun Glare | High | [Anglada-Escudé et al. 2016](https://www.nature.com/articles/nature19106) | `ADASTRA_SUN_GLARE_MULT` | `1.0` | Standard glare. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | Mod handles sky elements. |
| Stars (Daylight) | Hidden during day | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_STARS_DAYLIGHT` | `0` | Atmosphere filters stars in daytime. |
| Stars Quantity | Standard ($1500$) | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_STAR_AMOUNT_OFFSET` | `1` | Standard density. |
| Stars Brightness | High contrast | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `1.0` | Standard brightness. |
| Fog Color | Cool blue-grey | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_FOG_COLOR` | `vec3(0.30, 0.36, 0.48)` | Matches sky colors. |
| Fog Density | Default cold | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_FOG_DENSITY_MULT` | `1.0` | Default density. |
| Clouds | Enabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_CLOUDS_ENABLED` | `1` | Keep default sky clouds. |
| Rain Visuals | Disabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | Glacio is frozen; no liquid rain. |
| Snow Visuals | Enabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_WEATHER_SNOW_ENABLED` | `1` | Snow is active. |
| Volumetric Light | Standard | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_VL_MULT` | `1.0` | Standard lightshaft scattering. |
| Aurora | Enabled | [Ad Astra Mod Biomes](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_AURORA_ENABLED` | `1` | Aurora borealis active. |
| Rainbow | Disabled | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_RAINBOW_ENABLED` | `0` | No rain. |
| Nebula | Enabled | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) | `ADASTRA_NEBULA_ENABLED` | `1` | Default nebula active. |
| Axial Tilt Override | Fictional ($20.0^\circ$) | [Ad Astra Mod wiki](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `20` | Custom axial tilt. |

### Tempering deviations
- **Tidal-Lock Deviation:** Proxima Centauri b is likely tidally locked, meaning its day length is infinite (or matches its $11.2\text{-day}$ orbital period). For gameplay purposes, we utilize the standard Minecraft day/night cycle.
- **Fictional Sun Angle:** Axial tilt `ADASTRA_SUN_ANGLE_OVERRIDE` is set to a fictional value of `20` to give the parent star a tilted path.

### Mod-facts
- **Weather and Precipitation:** Glacio biome is snowy; precipitation consists solely of snow. `ADASTRA_WEATHER_SNOW_ENABLED` is `1` and `ADASTRA_WEATHER_RAIN_ENABLED` is `0`.

---

## Orbits

### Astronomical Constants
- **Environment:** Earth/Moon/Mars/Venus/Mercury/Glacio Orbits (Vacuum space).
  - *Source:* [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/)
- **Solar Irradiance:** $1.0\times$ Earth-orbit baseline.
  - *Source:* [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/)
- **Atmospheric Composition:** None (Vacuum).
  - *Source:* [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/)

### Preset Variables
| Physical Quantity | Real Value + Unit | Source Citation (URL) | Shader Constant (Macro Name) | Chosen Value | Derivation/Tempering Note |
| --- | --- | --- | --- | --- | --- |
| Irradiance | $1361 \text{ W/m}^2$ | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_LIGHT_MULT` | `1.2` | Slightly elevated solar constant outside atmosphere. |
| Light Color | $5778\text{ K}$ (Direct sun) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_LIGHT_COLOR` | `vec3(1.0, 0.99, 0.97)` | White harsh direct sun. |
| Ambient Light (Day) | Space background | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_AMBIENT_DAY` | `vec3(0.04, 0.04, 0.045)` | Playable ambient floor for space structures. |
| Ambient Light (Night) | Space background | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_AMBIENT_NIGHT` | `vec3(0.03, 0.03, 0.035)` | Starlight floor. |
| Sky Color Up (Day) | Vacuum (Black) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SKY_UP` | `vec3(0.0)` | Black sky. |
| Sky Color Mid (Day) | Vacuum (Black) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SKY_MID` | `vec3(0.0)` | Black sky. |
| Sky Color Horizon (Day) | Vacuum (Black) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SKY_HORIZON` | `vec3(0.0)` | Black sky. |
| Sunset Tint | Vacuum (No sunset) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SUNSET_TINT` | `vec3(0.0)` | No sunset. |
| Sun Angular Size | $0.53^\circ$ | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SUN_SIZE_MULT` | `1.0` | Standard sun size. |
| Sun Visibility | Visible | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SUN_VISIBLE` | `1` | Sun directly visible. |
| Sun Glare | High contrast | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SUN_GLARE_MULT` | `1.0` | Unattenuated glare. |
| Shader Moon | Disabled | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_MOON_VISIBLE` | `0` | Mod sky renderer handles planet billboards. |
| Stars (Daylight) | Visible in day | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_STARS_DAYLIGHT` | `1` | Stars visible at all times. |
| Stars Quantity | $13000$ stars (mod) | [Ad Astra ModSkyRenderer](https://github.com/terrarium-earth/Ad-Astra) | `ADASTRA_STAR_AMOUNT_OFFSET` | `2` | Maximum star density. |
| Stars Brightness | High contrast | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_STAR_BRIGHTNESS_MULT` | `1.5` | Elevated star brightness. |
| Fog Color | Vacuum (Black) | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_FOG_COLOR` | `vec3(0.0)` | No scattering. |
| Fog Density | $0$ | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_FOG_DENSITY_MULT` | `0.0` | Disabled. |
| Clouds | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_CLOUDS_ENABLED` | `0` | No clouds in orbit. |
| Rain Visuals | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_WEATHER_RAIN_ENABLED` | `0` | No weather. |
| Snow Visuals | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_WEATHER_SNOW_ENABLED` | `0` | No weather. |
| Volumetric Light | $0$ | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_VL_MULT` | `0.0` | No volumetric light. |
| Aurora | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_AURORA_ENABLED` | `0` | No atmospheric interaction. |
| Rainbow | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_RAINBOW_ENABLED` | `0` | No rain. |
| Nebula | Disabled | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_NEBULA_ENABLED` | `0` | Space background. |
| Axial Tilt Override | $0.0^\circ$ | [NASA Space Physics](https://nssdc.gsfc.nasa.gov/planetary/factsheet/) | `ADASTRA_SUN_ANGLE_OVERRIDE` | `0` | Normalized sun path. |

### Tempering deviations
- **Shared Orbit Preset:** All 6 planet orbits share a single Orbit preset. Physically, Mercury Orbit would receive $6.67\times$ solar irradiance and Mars Orbit would receive $0.431\times$. They are unified under a single $1.2\times$ preset for structural simplicity.

### Mod-facts
- **Sky Billboards:** Mod renders the parent planet billboard (Earth from Orbit, Moon from Moon Orbit, etc.) via `ModSkyRenderer`. Standard shader moon is disabled (`ADASTRA_MOON_VISIBLE 0`).
