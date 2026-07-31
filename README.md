# Ad Astra dimension-preset patcher

This patcher copies a pristine Complementary Reimagined + Euphoria Patches shader pack into `dist/` and applies the declarative operations in `patches/manifest.toml`. It adds six Iris custom world folders, routes all eleven Ad Astra dimensions to them, and injects fixed science-derived GLSL presets without modifying the source pack.

## Requirements

- Python 3.11 or newer.
- A pristine supported shader-pack directory beside this repository.
- Iris or Oculus with Iris-style `shaders/dimension.properties` custom-folder support. Iris documents that the folder name can be arbitrary: https://github.com/IrisShaders/docs/blob/77f47e5/src/content/docs/current/Reference/Miscellaneous/dimension_properties.mdx
- **OptiFine is NOT supported — the arbitrary custom-dimension-folder feature (`dimension.world_moon=...` etc.) is Iris/Oculus-specific.**

## Quickstart

From the repository root, run:

```text
python -m patcher apply
```

The command leaves the original pack untouched and writes the patched shader pack to the relative `dist/` directory. Copy that generated pack into the game's `shaderpacks/` directory, then select it through Iris or Oculus.

To ship one file instead of a folder, package the generated tree:

```text
python -m patcher package
```

This writes `dist/<patched-pack>.zip` beside the generated folder, never inside it. Drop that `.zip` straight into `shaderpacks/`: Iris loads zipped packs natively and lists them by filename, extension included. The archive keeps `shaders/` at its root, which is the layout Iris resolves first, and it is byte-reproducible, so repackaging an unchanged tree yields an identical file. Use `--dist` to package a different tree and `--out` to choose the archive path.

## Reproducing a pack update

1. **Drop the new pack version next to the old one.**
   Put the new supported pack directory beside the existing pristine directory; use a relative folder name such as `ComplementaryReimagined_<new-version>/`.
2. **Run `verify-base --pack <new>` to see drift.**
   ```text
   python -m patcher verify-base --pack "<new-pack>"
   ```
3. **Run `check --pack <new>` for per-operation anchor status.**
   ```text
   python -m patcher check --pack "<new-pack>"
   ```
4. **Fix stale anchors in the manifest.**
   Locate the new equivalent text and update the affected `anchor` and/or `target` in `patches/manifest.toml`.
5. **Run `baseline --write`.**
   ```text
   python -m patcher baseline --pack "<new-pack>" --write
   ```
6. **Run `apply` and `validate`.**
   ```text
   python -m patcher apply --pack "<new-pack>" --out "dist/<new-pack> + AdAstra"
   python -m patcher validate --dist "dist/<new-pack> + AdAstra"
   ```
7. **Run `pytest`.**
   ```text
   python -m pytest -q
   ```
8. **Run `document` and commit.**
   ```text
   python -m patcher document
   ```
   Review and commit the manifest, baseline, generated `docs/PATCHES.md`, `README.md`, and tests together.

## Validation and in-game QA

The GLSL validator is structural-only: it checks preprocessor balance, macro coverage, include resolution, and related textual invariants. It does **not** invoke a real GLSL compiler and cannot prove that Minecraft renders every shader path correctly. Follow the human in-game checklist in `docs/INGAME_QA.md` for per-dimension visual checks and the custom-folder directive risk.
